from langchain_core.tools import tool

from sqlalchemy import select

from sqlalchemy.orm import Session, defer

from app.db.session import SessionLocal

from app.models.job import Job

from app.schemas.job import JobResponse

from app.schemas.search import SearchFilters

from app.schemas.recommendation import (
    RecommendationRequest
)

from app.repositories.profile_repository import (
    get_profile
)

from app.repositories.search_repository import (
    build_filters
)

from app.services.search import (
    search_jobs as execute_search
)

from app.services.recommendation import (
    recommend_jobs as execute_recommendations
)

from app.services.ranking import score_job


def job_card(job: JobResponse) -> dict:

    work_mode = job.work_mode

    if not work_mode and job.requirements:

        work_mode = job.requirements.work_mode

    return {
        "id": job.id,

        "title": job.title,

        "company": job.company,

        "location": job.location,

        "work_mode": work_mode,

        "job_type": job.job_type,

        "job_url": job.job_url
    }


def find_active_job(
    db: Session,
    job_id: int
) -> Job | None:

    stmt = (

        select(Job)

        .options(defer(Job.embedding))

        .where(
            Job.id == job_id,

            *build_filters(
                SearchFilters()
            )
        )
    )

    return db.scalar(stmt)


def gap_details(
    job: Job,
    profile
) -> dict:

    result = score_job(

        job=JobResponse.model_validate(job),

        profile=profile,

        relevance=0.0,

        explicit_experience=(
            job.experience_required
        )
    )

    # Do not expose the overall ranking score here,
    # because query relevance is unavailable.
    return {
        "skill_match": (
            result["components"]["skills"]
        ),

        "experience_match": (
            result["components"]["experience"]
        ),

        "estimated_experience": (
            result["estimated_experience"]
        ),

        "matched_skills": (
            result["matched_skills"]
        ),

        "missing_skills": (
            result["missing_skills"]
        ),

        "missing_requirement_groups": (
            result["missing_requirement_groups"]
        ),

        "missing_optional_skills": (
            result["missing_optional_skills"]
        ),

        "other_alternatives": (
            result["other_alternatives"]
        ),

        "other_missing_skills": (
            result["other_missing_skills"]
        ),

        "skill_source": result["skill_source"],

        "reasons": result["reasons"]
    }


def build_tools(user_id: int):

    @tool
    def search_jobs(
        query: str,
        limit: int = 5,
        location: str | None = None,
        work_mode: str | None = None,
        job_type: str | None = None
    ) -> dict:
        """Search active jobs using hybrid retrieval.
        Use for general job discovery. Apply explicit
        location, work-mode and job-type filters when requested.
        """

        if not query.strip():
            return {"error": "Search query is empty"}

        limit = max(1, min(limit, 10))

        with SessionLocal() as db:

            result = execute_search(

                db=db,

                query=query[:500],

                mode="hybrid",

                limit=limit,

                filters=SearchFilters(
                    location=location,
                    work_mode=work_mode,
                    job_type=job_type
                )
            )

            return {

                "total_returned": (
                    result.total_returned
                ),

                "jobs": [

                    {
                        **job_card(hit.job),

                        "rank": hit.rank
                    }

                    for hit in result.results
                ]
            }


    @tool
    def recommend_jobs(
        query: str | None = None,
        limit: int = 5,
        location: str | None = None,
        work_mode: str | None = None,
        job_type: str | None = None
    ) -> dict:
        """Recommend jobs based on the current candidate's
        saved skills, experience and preferences.
        Use whenever the user asks for jobs suitable for them.
        """

        with SessionLocal() as db:

            profile = get_profile(
                db,
                user_id
            )

            if profile is None:

                return {
                    "error": (
                        "Candidate profile not found. "
                        "Upload and save a resume first."
                    )
                }

            result = execute_recommendations(

                db=db,

                profile=profile,

                request=RecommendationRequest(

                    query=(
                        query[:500]
                        if query else None
                    ),

                    limit=max(
                        1,
                        min(limit, 10)
                    ),

                    filters=SearchFilters(
                        location=location,
                        work_mode=work_mode,
                        job_type=job_type
                    ),

                    strict_experience=True
                )
            )

            return {

                "total_returned": (
                    result.total_returned
                ),

                "jobs": [

                    {
                        **job_card(hit.job),

                        "rank": hit.rank,

                        "match_score": (
                            hit.match_score
                        ),

                        "matched_skills": (
                            hit.matched_skills
                        ),

                        "missing_skills": (
                            hit.missing_skills
                        ),

                        "missing_requirement_groups": (
                            hit.missing_requirement_groups
                        ),

                        "missing_optional_skills": (
                            hit.missing_optional_skills
                        ),

                        "other_alternatives": (
                            hit.other_alternatives
                        ),

                        "other_missing_skills": (
                            hit.other_missing_skills
                        ),

                        "skill_source": (
                            hit.skill_source
                        ),

                        "reasons": hit.reasons
                    }

                    for hit in result.recommendations
                ]
            }


    @tool
    def get_candidate_profile() -> dict:
        """Retrieve the current candidate's confirmed
        skills, education, experience and job preferences.
        """

        with SessionLocal() as db:

            profile = get_profile(
                db,
                user_id
            )

            if profile is None:

                return {
                    "error": "Candidate profile not found"
                }

            return profile.model_dump(
                mode="json",
                exclude={"user_id"}
            )


    @tool
    def get_job_details(
        job_id: int
    ) -> dict:
        """Retrieve the description, structured requirements
        and application link for an active job ID.
        """

        with SessionLocal() as db:

            job = find_active_job(
                db,
                job_id
            )

            if job is None:

                return {
                    "error": "Active job not found"
                }

            response = JobResponse.model_validate(
                job
            )

            return {
                "jobs": [

                    {
                        **job_card(response),

                        "description": (
                            job.description[:5000]
                        ),

                        "description_truncated": (
                            len(job.description) > 5000
                        ),

                        "requirements": (
                            job.requirements
                        ),

                        "experience_required": (
                            job.experience_required
                        )
                    }
                ]
            }


    @tool
    def analyse_skill_gap(
        job_id: int
    ) -> dict:
        """Analyse the current candidate's matched skills,
        missing requirement groups and optional skills
        for a particular active job.
        """

        with SessionLocal() as db:

            profile = get_profile(
                db,
                user_id
            )

            if profile is None:

                return {
                    "error": "Candidate profile not found"
                }

            job = find_active_job(
                db,
                job_id
            )

            if job is None:

                return {
                    "error": "Active job not found"
                }

            return {
                "jobs": [

                    {
                        **job_card(
                            JobResponse.model_validate(job)
                        ),

                        **gap_details(
                            job,
                            profile
                        )
                    }
                ]
            }


    @tool
    def compare_jobs(
        job_ids: list[int]
    ) -> dict:
        """Compare two to five active job IDs by location,
        work mode, technical requirements and candidate
        suitability when a saved profile exists.
        """

        unique_ids = list(
            dict.fromkeys(job_ids)
        )

        if not 2 <= len(unique_ids) <= 5:

            return {
                "error": "Provide two to five unique job IDs"
            }

        comparison = []
        not_found = []

        with SessionLocal() as db:

            profile = get_profile(
                db,
                user_id
            )

            for job_id in unique_ids:

                job = find_active_job(
                    db,
                    job_id
                )

                if job is None:

                    not_found.append(job_id)
                    continue

                item = {

                    **job_card(
                        JobResponse.model_validate(job)
                    ),

                    "requirements": job.requirements,

                    "description_excerpt": (
                        job.description[:1500]
                    )
                }

                if profile is not None:

                    item.update(
                        gap_details(
                            job,
                            profile
                        )
                    )

                comparison.append(item)

        return {
            "jobs": comparison,

            "not_found": not_found
        }


    return [

        search_jobs,

        recommend_jobs,

        get_candidate_profile,

        get_job_details,

        analyse_skill_gap,

        compare_jobs
    ]