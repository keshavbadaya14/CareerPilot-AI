from sqlalchemy import (
    select,
    func,
    text,
    literal_column,
    or_
)

from sqlalchemy.orm import Session

from app.models.job import Job
from app.schemas.search import SearchFilters


def build_filters(
    filters: SearchFilters
) -> list:

    conditions = [
        Job.is_active.is_(True),

        or_(
            Job.expires_at.is_(None),
            Job.expires_at > func.now()
        )
    ]

    if filters.location:

        conditions.append(
            func.lower(Job.location).contains(
                filters.location.strip().lower(),
                autoescape=True
            )
        )

    if filters.job_type:

        conditions.append(
            func.lower(Job.job_type)
            == filters.job_type.strip().lower()
        )

    if filters.work_mode:

        effective_work_mode = func.coalesce(

            Job.work_mode,

            Job.requirements["work_mode"].astext
        )

        conditions.append(

            func.lower(effective_work_mode)

            == filters.work_mode.strip().lower()
        )

    if filters.company:

        conditions.append(
            func.lower(Job.company)
            == filters.company.strip().lower()
        )

    if filters.source:

        conditions.append(
            Job.source == filters.source
        )

    return conditions


def semantic_search(
    db: Session,
    query_embedding: list[float],
    filters: SearchFilters,
    limit: int = 50
) -> list[tuple[int, float]]:

    conditions = build_filters(filters)

    conditions.append(
        Job.embedding.is_not(None)
    )

    # Improve filtered approximate vector retrieval.
    db.execute(
        text("SET LOCAL hnsw.ef_search = 100")
    )

    db.execute(
        text(
            "SET LOCAL hnsw.iterative_scan = strict_order"
        )
    )

    distance = Job.embedding.cosine_distance(
        query_embedding
    )

    stmt = (
        select(
            Job.id,
            distance.label("distance")
        )
        .where(*conditions)
        .order_by(distance.asc())
        .limit(limit)
    )

    rows = db.execute(stmt).all()

    results = [
        (
            job_id,
            1.0 - float(cosine_distance)
        )
        for job_id, cosine_distance in rows
    ]

    return sorted(
        results,
        key=lambda item: (-item[1], item[0])
    )


def keyword_search(
    db: Session,
    query: str,
    filters: SearchFilters,
    limit: int = 50
) -> list[tuple[int, float]]:

    conditions = build_filters(filters)

    document = literal_column(
        "to_tsvector('english', title || ' ' || description)"
    )

    search_query = func.websearch_to_tsquery(
        literal_column("'english'"),
        query
    )

    relevance = func.ts_rank(
        document,
        search_query
    )

    stmt = (
        select(
            Job.id,
            relevance.label("relevance")
        )
        .where(
            *conditions,
            document.op("@@")(search_query)
        )
        .order_by(
            relevance.desc(),
            Job.id.asc()
        )
        .limit(limit)
    )

    rows = db.execute(stmt).all()

    return [
        (job_id, float(score))
        for job_id, score in rows
    ]