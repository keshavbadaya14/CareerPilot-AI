from datetime import datetime, timezone

from unittest.mock import MagicMock

import pytest

from app.schemas.job import JobResponse

from app.schemas.profile import (
    ProfileResponse,
    ExtractedResume,
    UserPreferences
)

from app.schemas.search import (
    SearchHit,
    SearchResponse
)

from app.schemas.recommendation import (
    RecommendationRequest
)

from app.services.skills import (
    normalize_skills,
    extract_job_skills,
    calculate_skill_match
)

from app.services.ranking import (
    score_job,
    experience_match,
    estimate_experience
)

from app.services.resume_parser import (
    extract_pdf_text,
    parse_resume,
    ResumeParseError
)

from app.services.recommendation import (
    recommend_jobs
)


@pytest.fixture
def candidate():

    return ProfileResponse(

        user_id=1,

        skills=[
            "Python",
            "FastAPI",
            "Postgres"
        ],

        experience_years=0.5,

        education="B.Tech",

        preferences=UserPreferences(

            work_mode="remote",

            job_type="internship"
        )
    )


def make_job(

    title="Python Developer Intern",

    job_id=101

):

    return JobResponse(

        id=job_id,

        source="test",

        title=title,

        company="Example Company",

        description=(
            "Experience with Python, FastAPI, "
            "PostgreSQL and Docker."
        ),

        location="Remote",

        job_type="internship",

        work_mode="remote",

        skills=[],

        job_url="https://example.com/jobs",

        is_active=True,

        posted_at=None,

        created_at=datetime.now(
            timezone.utc
        )
    )


def test_skill_normalization():

    skills = normalize_skills([

        "Postgres",

        "React.js",

        "JS",

        "K8s"
    ])

    assert skills == {

        "postgresql",

        "react",

        "javascript",

        "kubernetes"
    }


def test_skill_extraction():

    result = extract_job_skills(

        "We use Python, FastAPI, "
        "PostgreSQL and Docker."
    )

    assert result == {

        "python",

        "fastapi",

        "postgresql",

        "docker"
    }


def test_skill_match():

    result = calculate_skill_match(

        ["Python", "FastAPI", "Postgres"],

        {
            "python",
            "fastapi",
            "postgresql",
            "docker"
        }
    )

    assert result["score"] == (
        pytest.approx(0.75)
    )

    assert result["missing"] == ["docker"]


def test_unknown_job_skills():

    result = calculate_skill_match(

        ["Python"],

        set()
    )

    assert result["score"] is None


def test_experience_match():

    assert experience_match(
        2, 2, "Developer"
    ) == 1.0

    assert experience_match(
        1, 2, "Developer"
    ) == 0.5

    assert experience_match(
        0, 5, "Developer"
    ) == 0.0


def test_experience_extraction():

    description = (
        "Candidates should have "
        "3+ years of software engineering "
        "experience."
    )

    assert estimate_experience(
        description
    ) == 3.0


def test_rank_favors_entry_level(
    candidate
):

    junior = make_job(
        "Python Developer Intern"
    )

    senior = make_job(
        "Senior Python Developer"
    )

    junior_score = score_job(

        junior,

        candidate,

        relevance=0.8
    )

    senior_score = score_job(

        senior,

        candidate,

        relevance=0.8
    )

    assert (

        junior_score["match_score"]

        > senior_score["match_score"]
    )


def test_invalid_pdf():

    with pytest.raises(
        ResumeParseError
    ):

        extract_pdf_text(
            b"This is not a PDF"
        )


def test_resume_structured_output(
    monkeypatch
):

    monkeypatch.setattr(

        "app.services.resume_parser.extract_pdf_text",

        lambda pdf: (
            "B.Tech student with Python "
            "and FastAPI skills. "
            "Email: demo@example.com"
        )
    )

    def fake_generate(prompt, schema):

        assert "demo@example.com" not in prompt

        assert "[EMAIL REMOVED]" in prompt

        return ExtractedResume(

            skills=[
                "Python",
                "FastAPI"
            ],

            experience_years=None,

            education="B.Tech",

            summary="Computer Science student"
        )

    monkeypatch.setattr(

        "app.services.resume_parser.generate_structured",

        fake_generate
    )

    result = parse_resume(
        b"mock-pdf"
    )

    assert "Python" in result.skills

    assert result.experience_years is None


def test_recommendation_experience_filter(

    candidate,

    monkeypatch
):

    junior = make_job(

        "Python Developer Intern",

        job_id=101
    )

    senior = make_job(

        "Senior Python Developer",

        job_id=102
    )

    fake_search = SearchResponse(

        query="Python developer",

        mode="hybrid",

        total_returned=2,

        latency_ms=10,

        results=[

            SearchHit(

                rank=1,

                job=senior
            ),

            SearchHit(

                rank=2,

                job=junior
            )
        ]
    )

    monkeypatch.setattr(

        "app.services.recommendation.search_jobs",

        lambda **kwargs: fake_search
    )

    db = MagicMock()

    db.execute.return_value.all.return_value = [

        (101, 0.0),

        (102, 5.0)
    ]

    result = recommend_jobs(

        db,

        candidate,

        RecommendationRequest(

            query="Python developer",

            strict_experience=True
        )
    )

    assert result.excluded_by_experience == 1

    assert result.total_returned == 1

    assert result.recommendations[0].job.id == 101

def test_rust_and_go_extraction():

    result = extract_job_skills(
        "Experience with Python, Rust, Go"
    )

    assert result == {
        "python",
        "rust",
        "golang"
    }


def test_go_false_positive():

    result = extract_job_skills(
        "Go to our careers page to apply."
    )

    assert "golang" not in result


def test_go_skill_normalization():

    assert normalize_skills(
        ["Go", "Golang"]
    ) == {"golang"}