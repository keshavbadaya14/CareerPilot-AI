from app.schemas.job_requirements import JobRequirements

from app.services.skills import normalize_skills


def match_job_requirements(
    candidate_skills: list[str],
    requirements: JobRequirements
) -> dict:

    candidate = normalize_skills(
        candidate_skills
    )

    required = set()
    missing = set()
    other_alternatives = set()

    missing_groups = []
    satisfied_groups = 0
    total_groups = 0

    for group in requirements.required_groups:

        alternatives = normalize_skills(
            group.alternatives
        )

        if not alternatives:
            continue

        total_groups += 1

        required.update(alternatives)

        if candidate & alternatives:

            satisfied_groups += 1

            other_alternatives.update(
                alternatives - candidate
            )

        else:

            missing.update(alternatives)

            missing_groups.append(
                sorted(alternatives)
            )

    optional = normalize_skills(
        requirements.optional_skills
    ) - required

    mentioned = normalize_skills(
        requirements.mentioned_skills
    ) - required - optional

    all_skills = (
        required | optional | mentioned
    )

    score = None

    if total_groups:

        score = (
            satisfied_groups / total_groups
        )

    return {
        "score": score,

        "matched": sorted(
            candidate & all_skills
        ),

        "missing": sorted(missing),

        "missing_requirement_groups": missing_groups,

        "missing_optional_skills": sorted(
            optional - candidate
        ),

        "other_alternatives": sorted(
            other_alternatives - missing
        ),

        "other_missing_skills": sorted(
            mentioned - candidate
        ),

        "skill_source": "llm_enriched"
    }