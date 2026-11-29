import re

from app.schemas.job import JobResponse

from app.schemas.profile import ProfileResponse

from app.services.skills import (
    extract_job_skills,
    normalize_skills,
    calculate_skill_match
)


RANKING_WEIGHTS = {

    "relevance": 0.40,

    "skills": 0.30,

    "experience": 0.20,

    "preferences": 0.10
}


SENIOR_TITLE_PATTERN = re.compile(

    r"\b(senior|sr|staff|principal|"
    r"director|manager|lead)\b",

    re.IGNORECASE
)


ENTRY_TITLE_PATTERN = re.compile(

    r"\b(intern|internship|junior|"
    r"graduate|entry.level|trainee)\b",

    re.IGNORECASE
)


EXPERIENCE_PATTERN = re.compile(

    r"\b(\d+(?:\.\d+)?)\s*\+\s*"
    r"years?\s+(?:of\s+)?"
    r"(?:\w+\s+){0,3}experience",

    re.IGNORECASE
)


def estimate_experience(
    description: str
) -> float | None:

    matches = EXPERIENCE_PATTERN.findall(
        description
    )

    values = [
        float(value)
        for value in matches
        if 0 <= float(value) <= 40
    ]

    return max(values) if values else None


def experience_match(
    candidate_years: float,
    required_years: float | None,
    job_title: str
) -> float:

    if required_years is not None:

        if required_years <= 0:
            return 1.0

        return min(
            candidate_years / required_years,
            1.0
        )

    if candidate_years < 2:

        if SENIOR_TITLE_PATTERN.search(job_title):

            return 0.2

        if ENTRY_TITLE_PATTERN.search(job_title):

            return 1.0

    # Unknown experience requirements.
    return 0.5


def preference_match(
    job: JobResponse,
    profile: ProfileResponse
) -> float:

    preferences = profile.preferences

    scores = []

    pairs = [

        (
            preferences.work_mode,
            job.work_mode
        ),

        (
            preferences.job_type,
            job.job_type
        )
    ]

    for preferred, actual in pairs:

        if not preferred:
            continue

        if not actual:

            scores.append(0.5)

        else:

            scores.append(
                float(
                    preferred.lower().strip()
                    == actual.lower().strip()
                )
            )

    if preferences.location:

        if job.location:

            scores.append(
                float(
                    preferences.location.lower()
                    in job.location.lower()
                )
            )

        else:

            scores.append(0.5)

    if preferences.preferred_roles:

        title = job.title.lower()

        role_match = any(

            role.strip().lower() in title

            for role in preferences.preferred_roles

            if role.strip()
        )

        scores.append(
            1.0 if role_match else 0.0
        )

    if not scores:
        return 0.5

    return sum(scores) / len(scores)


def relevance_from_rank(
    rank: int,
    candidate_count: int
) -> float:

    return max(

        0.0,

        1.0 - (
            (rank - 1)
            / max(candidate_count, 1)
        )
    )


def score_job(

    job: JobResponse,

    profile: ProfileResponse,

    relevance: float,

    explicit_experience: float | None = None

) -> dict:

    detected_skills = normalize_skills(
        job.skills
    )

    detected_skills.update(
        extract_job_skills(
            job.title + " " + job.description
        )
    )

    skill_result = calculate_skill_match(
        profile.skills,
        detected_skills
    )

    skill_score = skill_result["score"]

    if skill_score is None:

        # Unknown skills are not a perfect match.
        skill_score = 0.5

    estimated_experience = (
        explicit_experience
        if explicit_experience is not None
        else estimate_experience(
            job.description
        )
    )

    experience_score = experience_match(

        profile.experience_years,

        estimated_experience,

        job.title
    )

    preference_score = preference_match(
        job,
        profile
    )

    components = {

        "relevance": relevance,

        "skills": skill_score,

        "experience": experience_score,

        "preferences": preference_score
    }

    final_score = sum(

        RANKING_WEIGHTS[key] * value

        for key, value in components.items()
    )

    reasons = []

    if skill_result["matched"]:

        reasons.append(

            "Matched skills: "

            + ", ".join(
                skill_result["matched"][:5]
            )
        )

    if not detected_skills:

        reasons.append(
            "Technical requirements could not "
            "be determined from the skill catalog."
        )

    if estimated_experience is not None:

        label = (
            "Listed experience"
            if explicit_experience is not None
            else "Experience estimate from job text"
        )

        reasons.append(
            f"{label}: "
            f"{estimated_experience:g} years."
        )

    elif (

        profile.experience_years < 2

        and SENIOR_TITLE_PATTERN.search(
            job.title
        )
    ):

        reasons.append(
            "Senior-level title may be unsuitable "
            "for an early-career candidate."
        )

    else:

        reasons.append(
            "Minimum experience requirement "
            "is not confirmed."
        )

    if skill_result["missing"]:

        reasons.append(
            "Potential skill gaps: "

            + ", ".join(
                skill_result["missing"][:5]
            )
        )

    return {

        "match_score": round(
            final_score * 100,
            2
        ),

        "components": {

            key: round(value * 100, 2)

            for key, value in components.items()
        },

        "matched_skills": (
            skill_result["matched"]
        ),

        "missing_skills": (
            skill_result["missing"]
        ),

        "estimated_experience": (
            estimated_experience
        ),

        "reasons": reasons
    }