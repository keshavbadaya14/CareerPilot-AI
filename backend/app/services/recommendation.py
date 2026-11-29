from time import perf_counter

from sqlalchemy import select

from sqlalchemy.orm import Session

from app.models.job import Job

from app.schemas.profile import ProfileResponse

from app.schemas.recommendation import (
    RecommendationRequest,
    RecommendationHit,
    RecommendationResponse
)

from app.services.search import search_jobs

from app.services.ranking import (
    score_job,
    relevance_from_rank
)


def build_search_query(
    profile: ProfileResponse
) -> str:

    roles = [

        role.strip()

        for role in (
            profile.preferences.preferred_roles
        )

        if role.strip()
    ]

    skills = [

        skill.strip()

        for skill in profile.skills

        if skill.strip()
    ]

    if roles:

        query = (
            " ".join(roles[:3])
            + " "
            + " ".join(skills[:8])
        )

    else:

        query = (
            "Software engineering "
            + " ".join(skills[:12])
        )

    return query.strip()[:500]


def recommend_jobs(

    db: Session,

    profile: ProfileResponse,

    request: RecommendationRequest

) -> RecommendationResponse:

    start = perf_counter()

    query = (
        (request.query or "").strip()
        or build_search_query(profile)
    )

    retrieved = search_jobs(

        db=db,

        query=query,

        mode="hybrid",

        limit=50,

        filters=request.filters
    )

    candidates = retrieved.results

    job_ids = [
        hit.job.id
        for hit in candidates
    ]

    experience_requirements = {}

    if job_ids:

        rows = db.execute(

            select(
                Job.id,
                Job.experience_required
            )

            .where(Job.id.in_(job_ids))

        ).all()

        experience_requirements = dict(
            rows
        )

    ranked_jobs = []

    excluded = 0

    for hit in candidates:

        job = hit.job

        required_years = (
            experience_requirements.get(
                job.id
            )
        )

        if (

            request.strict_experience

            and required_years is not None

            and required_years
            > profile.experience_years
        ):

            excluded += 1

            continue

        relevance = relevance_from_rank(

            hit.rank,

            len(candidates)
        )

        result = score_job(

            job=job,

            profile=profile,

            relevance=relevance,

            explicit_experience=(
                required_years
            )
        )

        ranked_jobs.append(

            RecommendationHit(

                rank=0,

                job=job,

                **result
            )
        )

    ranked_jobs.sort(

        key=lambda item: (

            -item.match_score,

            item.job.id
        )
    )

    final_results = ranked_jobs[
        :request.limit
    ]

    for rank, item in enumerate(
        final_results,
        start=1
    ):

        item.rank = rank

    latency_ms = (
        perf_counter() - start
    ) * 1000

    return RecommendationResponse(

        user_id=profile.user_id,

        query=query,

        candidates_evaluated=(
            len(candidates)
        ),

        excluded_by_experience=excluded,

        total_returned=len(final_results),

        latency_ms=round(latency_ms, 2),

        recommendations=final_results
    )