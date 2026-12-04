import httpx

from sqlalchemy.exc import OperationalError

from app.core.config import settings

from app.workers.celery_app import celery_app

from app.services.ingestion import ingest_board

from app.providers.greenhouse import (
    RetryableSourceError
)

from app.services.indexing import (
    embed_pending_jobs
)

from app.services.enrichment import enrich_pending_jobs

@celery_app.task(
    name="careerpilot.ingest_board",

    autoretry_for=(
        httpx.TransportError,
        RetryableSourceError,
        OperationalError
    ),

    retry_backoff=60,

    retry_backoff_max=900,

    retry_jitter=True,

    retry_kwargs={
        "max_retries": 3
    }
)
def ingest_board_task(
    board: str,
    company: str
):

    return ingest_board(
        board,
        company
    )


@celery_app.task(
    name="careerpilot.ingest_all"
)
def ingest_all_jobs():

    queued = 0

    for board, company in (
        settings.GREENHOUSE_BOARDS.items()
    ):

        ingest_board_task.delay(
            board,
            company
        )

        queued += 1

    return {
        "boards_queued": queued
    }

@celery_app.task(
    name="careerpilot.generate_embeddings",

    queue="embeddings",

    autoretry_for=(
        OperationalError,
    ),

    retry_backoff=60,

    retry_kwargs={
        "max_retries": 3
    }
)
def generate_embeddings_task():

    return embed_pending_jobs(
        batch_size=16,
        max_batches=10
    )

@celery_app.task(
    name="careerpilot.enrich_jobs"
)
def enrich_jobs_task():

    if not settings.JOB_ENRICHMENT_ENABLED:

        return {
            "status": "disabled"
        }

    return enrich_pending_jobs(
        limit=settings.JOB_ENRICHMENT_BATCH_SIZE
    )