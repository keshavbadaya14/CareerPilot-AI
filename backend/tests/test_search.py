from uuid import uuid4

import pytest

from sqlalchemy import text

from app.db.session import SessionLocal
from app.models.job import Job

from app.schemas.search import SearchFilters

from app.services.fusion import (
    reciprocal_rank_fusion
)

from app.services.search import search_jobs

from app.services.indexing import (
    PendingJob,
    store_embedding
)


VECTOR_A = [1.0] + [0.0] * 383

VECTOR_B = [0.0, 1.0] + [0.0] * 382


@pytest.fixture
def search_dataset():

    source = f"test-search:{uuid4().hex}"

    with SessionLocal() as db:

        try:

            job1 = Job(
                source=source,
                external_id="101",
                title="Python Developer",
                company="Test Company",
                description="Python FastAPI PostgreSQL",
                job_url="https://example.com/jobs/101",
                location="Remote",
                work_mode="remote",
                job_type="internship",
                embedding=VECTOR_A,
                is_active=True
            )

            job2 = Job(
                source=source,
                external_id="102",
                title="UI Designer",
                company="Test Company",
                description="Figma graphic design",
                job_url="https://example.com/jobs/102",
                location="Delhi",
                work_mode="onsite",
                embedding=VECTOR_B,
                is_active=True
            )

            job3 = Job(
                source=source,
                external_id="103",
                title="Python Engineer",
                company="Test Company",
                description="Python FastAPI",
                job_url="https://example.com/jobs/103",
                embedding=VECTOR_A,
                is_active=False
            )

            db.add_all([
                job1,
                job2,
                job3
            ])

            db.flush()

            # Use exact retrieval for deterministic tests.
            db.execute(
                text(
                    "SET LOCAL enable_indexscan = off"
                )
            )

            yield db, source, job1, job2

        finally:

            db.rollback()


def test_rrf_ranking():

    results = reciprocal_rank_fusion(
        [
            [1, 2, 3],
            [2, 4, 1]
        ]
    )

    ranked_ids = [
        job_id
        for job_id, _ in results
    ]

    assert ranked_ids == [2, 1, 4, 3]


def test_rrf_duplicate_handling():

    results = reciprocal_rank_fusion(
        [
            [1, 1, 2],
            [2, 3]
        ]
    )

    scores = dict(results)

    assert scores[1] == pytest.approx(
        1 / 61
    )

    assert len(results) == 3


def test_rrf_empty_results():

    assert reciprocal_rank_fusion(
        [[], []]
    ) == []


def test_keyword_search(search_dataset):

    db, source, job1, job2 = search_dataset

    result = search_jobs(
        db=db,
        query="Python",
        mode="keyword",
        limit=10,
        filters=SearchFilters(
            source=source
        )
    )

    assert result.total_returned == 1

    assert result.results[0].job.id == job1.id

    assert result.results[0].keyword_score > 0


def test_semantic_search(
    search_dataset,
    monkeypatch
):

    db, source, job1, job2 = search_dataset

    monkeypatch.setattr(
        "app.services.search.encode_query",
        lambda query: VECTOR_A
    )

    result = search_jobs(
        db=db,
        query="Backend development",
        mode="semantic",
        filters=SearchFilters(
            source=source
        )
    )

    assert result.total_returned == 2

    assert result.results[0].job.id == job1.id

    assert (
        result.results[0].semantic_score
        == pytest.approx(1.0)
    )


def test_hybrid_search_with_filters(
    search_dataset,
    monkeypatch
):

    db, source, job1, job2 = search_dataset

    monkeypatch.setattr(
        "app.services.search.encode_query",
        lambda query: VECTOR_A
    )

    result = search_jobs(
        db=db,
        query="Python",
        mode="hybrid",
        filters=SearchFilters(
            source=source,
            work_mode="remote",
            job_type="internship"
        )
    )

    assert result.total_returned == 1

    assert result.results[0].job.id == job1.id

    assert result.results[0].rrf_score > 0


def test_stale_embedding_protection(
    search_dataset
):

    db, source, job1, job2 = search_dataset

    job1.embedding = None

    job1.content_hash = "a" * 64

    db.flush()

    pending = PendingJob(
        id=job1.id,
        title=job1.title,
        company=job1.company,
        description=job1.description,
        content_hash=job1.content_hash
    )

    # Simulate a concurrent ingestion update.
    job1.content_hash = "b" * 64

    job1.description = (
        "Updated Python job with Docker"
    )

    db.flush()

    updated = store_embedding(
        db,
        pending,
        VECTOR_A
    )

    db.refresh(job1)

    assert updated == 0

    assert job1.embedding is None


def test_store_valid_embedding(
    search_dataset
):

    db, source, job1, job2 = search_dataset

    job1.embedding = None

    db.flush()

    pending = PendingJob(
        id=job1.id,
        title=job1.title,
        company=job1.company,
        description=job1.description,
        content_hash=job1.content_hash
    )

    updated = store_embedding(
        db,
        pending,
        VECTOR_A
    )

    db.refresh(job1)

    assert updated == 1

    assert len(job1.embedding) == 384