from datetime import datetime, timezone

from uuid import uuid4

import pytest

from sqlalchemy import select

from app.db.session import SessionLocal

from app.models.job import Job

from app.schemas.job_requirements import (
    JobRequirements,
    SkillGroup
)

from app.services.requirement_matching import (
    match_job_requirements
)

from app.services.job_requirements import (
    extract_job_requirements
)

from app.providers.greenhouse import normalize_job

from app.repositories.job_repository import (
    upsert_jobs
)


def sample_requirements():

    return JobRequirements(

        required_groups=[

            SkillGroup(

                alternatives=[
                    "Python",
                    "Rust",
                    "Go"
                ],

                evidence=(
                    "Python, Rust or Go required."
                )
            ),

            SkillGroup(

                alternatives=["Docker"],

                evidence="Docker required."
            )
        ],

        optional_skills=[
            "Kubernetes"
        ],

        mentioned_skills=[
            "Terraform"
        ],

        minimum_experience_years=None,

        work_mode="onsite"
    )


def test_alternative_requirements():

    result = match_job_requirements(

        ["Python", "Docker"],

        sample_requirements()
    )

    assert result["score"] == 1.0

    assert result["missing"] == []

    assert result["other_alternatives"] == [

        "golang",

        "rust"
    ]


def test_missing_required_group():

    result = match_job_requirements(

        ["Python"],

        sample_requirements()
    )

    assert result["score"] == 0.5

    assert result["missing"] == [
        "docker"
    ]

    assert result["missing_requirement_groups"] == [
        ["docker"]
    ]


def test_optional_skills():

    result = match_job_requirements(

        ["Python", "Docker"],

        sample_requirements()
    )

    assert result["missing_optional_skills"] == [
        "kubernetes"
    ]

    assert result["other_missing_skills"] == [
        "terraform"
    ]

    assert result["score"] == 1.0


def test_invalid_evidence(monkeypatch):

    monkeypatch.setattr(

        "app.services.job_requirements.generate_structured",

        lambda prompt, schema: sample_requirements()
    )

    with pytest.raises(ValueError):

        extract_job_requirements(

            "Software Engineer",

            "Experience with Java is required."
        )


def test_requirements_invalidation():

    board = f"test-{uuid4().hex}"

    raw_job = {

        "id": 123,

        "title": "Software Engineer",

        "content": "<p>Python required.</p>",

        "location": {
            "name": "Remote"
        },

        "absolute_url": (
            "https://example.com/jobs/123"
        )
    }

    job = normalize_job(

        raw_job,

        board,

        "Test Company"
    )

    now = datetime.now(timezone.utc)

    with SessionLocal() as db:

        try:

            upsert_jobs(
                db,
                [job],
                now
            )

            stored = db.scalar(

                select(Job)

                .where(
                    Job.source == job.source
                )
            )

            stored.requirements = (
                sample_requirements().model_dump(
                    mode="json"
                )
            )

            db.flush()

            # Unchanged content preserves requirements.
            upsert_jobs(
                db,
                [job],
                now
            )

            db.expire_all()

            assert stored.requirements is not None

            # Modified content invalidates requirements.
            raw_job["content"] = (
                "<p>Python and Rust required.</p>"
            )

            changed_job = normalize_job(

                raw_job,

                board,

                "Test Company"
            )

            upsert_jobs(

                db,

                [changed_job],

                now
            )

            db.expire_all()

            assert stored.requirements is None

        finally:

            db.rollback()