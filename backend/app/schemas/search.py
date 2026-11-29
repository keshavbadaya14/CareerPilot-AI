from typing import Literal

from pydantic import BaseModel

from app.schemas.job import JobResponse


SearchMode = Literal[
    "keyword",
    "semantic",
    "hybrid"
]


class SearchFilters(BaseModel):

    location: str | None = None

    job_type: str | None = None

    work_mode: str | None = None

    company: str | None = None

    source: str | None = None


class SearchHit(BaseModel):

    rank: int

    job: JobResponse

    semantic_score: float | None = None

    keyword_score: float | None = None

    rrf_score: float | None = None


class SearchResponse(BaseModel):

    query: str

    mode: SearchMode

    total_returned: int

    latency_ms: float

    results: list[SearchHit]