from time import perf_counter

from sqlalchemy import select
from sqlalchemy.orm import Session, defer

from app.models.job import Job

from app.schemas.job import JobResponse

from app.schemas.search import (
    SearchMode,
    SearchFilters,
    SearchHit,
    SearchResponse
)

from app.services.embeddings import encode_query

from app.services.fusion import (
    reciprocal_rank_fusion
)

from app.repositories.search_repository import (
    semantic_search,
    keyword_search,
    build_filters
)


def search_jobs(
    db: Session,
    query: str,
    mode: SearchMode = "hybrid",
    limit: int = 10,
    filters: SearchFilters | None = None
) -> SearchResponse:

    start_time = perf_counter()

    query = query.strip()

    if not query:
        raise ValueError("Search query is empty")

    if mode not in ("keyword", "semantic", "hybrid"):
        raise ValueError("Invalid search mode")

    if not 1 <= limit <= 50:
        raise ValueError("Invalid result limit")

    filters = filters or SearchFilters()

    candidate_limit = max(50, limit * 3)

    semantic_results = []
    keyword_results = []

    if mode in ("semantic", "hybrid"):

        query_embedding = encode_query(query)

        semantic_results = semantic_search(
            db,
            query_embedding,
            filters,
            candidate_limit
        )

    if mode in ("keyword", "hybrid"):

        keyword_results = keyword_search(
            db,
            query,
            filters,
            candidate_limit
        )

    semantic_scores = dict(semantic_results)
    keyword_scores = dict(keyword_results)

    rrf_scores = {}

    if mode == "hybrid":

        semantic_ids = [
            job_id
            for job_id, _ in semantic_results
        ]

        keyword_ids = [
            job_id
            for job_id, _ in keyword_results
        ]

        fused_results = reciprocal_rank_fusion(
            [
                semantic_ids,
                keyword_ids
            ]
        )

        rrf_scores = dict(fused_results)

        ranked_ids = [
            job_id
            for job_id, _ in fused_results
        ]

    elif mode == "semantic":

        ranked_ids = [
            job_id
            for job_id, _ in semantic_results
        ]

    else:

        ranked_ids = [
            job_id
            for job_id, _ in keyword_results
        ]

    results = []

    if ranked_ids:

        stmt = (
            select(Job)
            .options(defer(Job.embedding))
            .where(
                Job.id.in_(ranked_ids),
                *build_filters(filters)
            )
        )

        jobs = db.scalars(stmt).all()

        job_map = {
            job.id: job
            for job in jobs
        }

        for job_id in ranked_ids:

            job = job_map.get(job_id)

            if job is None:
                continue

            results.append(
                SearchHit(
                    rank=len(results) + 1,

                    job=JobResponse.model_validate(
                        job
                    ),

                    semantic_score=semantic_scores.get(
                        job_id
                    ),

                    keyword_score=keyword_scores.get(
                        job_id
                    ),

                    rrf_score=rrf_scores.get(
                        job_id
                    )
                )
            )

            if len(results) >= limit:
                break

    latency_ms = (
        perf_counter() - start_time
    ) * 1000

    return SearchResponse(
        query=query,
        mode=mode,
        total_returned=len(results),
        latency_ms=round(latency_ms, 2),
        results=results
    )