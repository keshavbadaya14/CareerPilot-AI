import argparse
import logging

from dataclasses import dataclass

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.job import Job

from app.services.embeddings import encode_jobs


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PendingJob:

    id: int
    title: str
    company: str
    description: str
    content_hash: str | None


def fetch_pending_jobs(
    db: Session,
    batch_size: int
) -> list[PendingJob]:

    stmt = (
        select(
            Job.id,
            Job.title,
            Job.company,
            Job.description,
            Job.content_hash
        )
        .where(
            Job.is_active.is_(True),
            Job.embedding.is_(None)
        )
        .order_by(Job.id)
        .limit(batch_size)
    )

    rows = db.execute(stmt).all()

    return [
        PendingJob(*row)
        for row in rows
    ]


def store_embedding(
    db: Session,
    job: PendingJob,
    embedding: list[float]
) -> int:

    stmt = (
        update(Job)
        .where(
            Job.id == job.id,
            Job.is_active.is_(True),
            Job.embedding.is_(None),

            Job.content_hash.is_not_distinct_from(
                job.content_hash
            ),

            Job.title == job.title,
            Job.company == job.company,
            Job.description == job.description
        )
        .values(
            embedding=embedding
        )
        .execution_options(
            synchronize_session=False
        )
    )

    result = db.execute(stmt)

    return result.rowcount


def embed_pending_jobs(
    batch_size: int = 16,
    max_batches: int = 100
) -> dict:

    if batch_size < 1 or max_batches < 1:
        raise ValueError(
            "Batch sizes must be positive"
        )

    generated = 0
    skipped = 0

    for batch_number in range(max_batches):

        # Short read transaction.
        with SessionLocal() as db:

            pending = fetch_pending_jobs(
                db,
                batch_size
            )

        if not pending:
            break

        # Generate vectors outside the DB transaction.
        inputs = [
            (
                job.title,
                job.company,
                job.description
            )
            for job in pending
        ]

        embeddings = encode_jobs(inputs)

        if len(embeddings) != len(pending):
            raise RuntimeError(
                "Embedding count mismatch"
            )

        # Short write transaction.
        with SessionLocal.begin() as db:

            for job, embedding in zip(
                pending,
                embeddings
            ):

                updated = store_embedding(
                    db,
                    job,
                    embedding
                )

                generated += updated

                if updated == 0:
                    skipped += 1

        logger.info(
            "Batch %s: generated=%s, skipped=%s",
            batch_number + 1,
            generated,
            skipped
        )

    return {
        "embeddings_generated": generated,
        "embeddings_skipped": skipped
    }


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO
    )

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--batch-size",
        type=int,
        default=16
    )

    parser.add_argument(
        "--max-batches",
        type=int,
        default=100
    )

    args = parser.parse_args()

    result = embed_pending_jobs(
        batch_size=args.batch_size,
        max_batches=args.max_batches
    )

    print(result)