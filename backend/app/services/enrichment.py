import argparse
import logging

from datetime import datetime, timezone, timedelta

from sqlalchemy import select, update, or_

from app.db.session import SessionLocal
from app.models.job import Job

from app.services.job_requirements import (
    extract_job_requirements
)

from app.services.llm import LLMServiceError

from sqlalchemy import case

logger = logging.getLogger(__name__)


def enrich_pending_jobs(
    limit: int = 3
) -> dict:

    if not 1 <= limit <= 20:
        raise ValueError("Invalid enrichment limit")

    cutoff = datetime.now(
        timezone.utc
    ) - timedelta(hours=1)

    with SessionLocal() as db:

        rows = db.execute(

            select(
                Job.id,
                Job.title,
                Job.description,
                Job.content_hash
            )

            .where(
                Job.is_active.is_(True),

                Job.requirements.is_(None),

                or_(
                    Job.requirements_checked_at.is_(None),

                    Job.requirements_checked_at < cutoff
                )
            )

            .order_by(
                case(
                    (Job.job_type == "internship", 0),
                    else_=1
                ),
                Job.id
            )

            .limit(limit)

        ).all()

    enriched = 0
    failed = 0
    skipped = 0

    for job_id, title, description, content_hash in rows:

        requirements = None
        error = None
        provider_failed = False

        try:

            requirements = extract_job_requirements(
                title,
                description
            ).model_dump(mode="json")

        except LLMServiceError as exc:

            error = type(exc).__name__
            provider_failed = True

            logger.warning(
                "Gemini enrichment failed for job %s",
                job_id
            )

        except ValueError as exc:

            error = type(exc).__name__

            logger.warning(
                "Invalid requirements for job %s",
                job_id
            )

        with SessionLocal.begin() as db:

            stmt = (

                update(Job)

                .where(
                    Job.id == job_id,

                    Job.is_active.is_(True),

                    Job.requirements.is_(None),

                    Job.content_hash.is_not_distinct_from(
                        content_hash
                    ),

                    Job.title == title,

                    Job.description == description
                )

                .values(
                    requirements=requirements,

                    requirements_checked_at=datetime.now(
                        timezone.utc
                    ),

                    requirements_error=error
                )

                .execution_options(
                    synchronize_session=False
                )
            )

            result = db.execute(stmt)

            if result.rowcount == 0:

                skipped += 1

            elif error:

                failed += 1

            else:

                enriched += 1

        # Avoid repeatedly calling an unavailable API.
        if provider_failed:
            break

    return {
        "enriched": enriched,
        "failed": failed,
        "skipped": skipped
    }


if __name__ == "__main__":

    logging.basicConfig(level=logging.INFO)

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=3
    )

    args = parser.parse_args()

    print(
        enrich_pending_jobs(args.limit)
    )