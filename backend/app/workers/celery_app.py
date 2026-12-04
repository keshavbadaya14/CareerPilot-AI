from celery import Celery

from app.core.config import settings


celery_app = Celery(

    "careerpilot",

    broker=settings.REDIS_URL,

    include=[
        "app.workers.tasks"
    ]
)


celery_app.conf.update(

    task_serializer="json",

    accept_content=["json"],

    task_ignore_result=True,

    timezone="UTC",

    enable_utc=True,

    broker_connection_retry_on_startup=True,

    worker_prefetch_multiplier=1,

    beat_schedule={

        "periodic-job-ingestion": {

            "task": "careerpilot.ingest_all",

            "schedule": (
                settings.INGESTION_INTERVAL_SECONDS
            ),

            "options": {
                "expires": 3600
            }
        },

        "periodic-embedding-generation": {

            "task": (
                "careerpilot.generate_embeddings"
            ),

            "schedule": (
                settings.EMBEDDING_INTERVAL_SECONDS
            ),

            "options": {
                "queue": "embeddings",
                "expires": 540
            }
        },

        "periodic-job-enrichment": {

            "task": "careerpilot.enrich_jobs",

            "schedule": (
                settings.JOB_ENRICHMENT_INTERVAL_SECONDS
            ),

            "options": {
                "expires": 840
            }
        },
    }
)