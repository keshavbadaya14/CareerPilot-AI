from pydantic import BaseModel, Field

from app.schemas.job import JobResponse

from app.schemas.search import SearchFilters


class RecommendationRequest(BaseModel):

    query: str | None = Field(
        default=None,
        max_length=500
    )

    limit: int = Field(
        default=10,
        ge=1,
        le=20
    )

    filters: SearchFilters = Field(
        default_factory=SearchFilters
    )

    strict_experience: bool = True


class RecommendationHit(BaseModel):

    rank: int

    job: JobResponse

    match_score: float

    components: dict[str, float]

    matched_skills: list[str]

    missing_skills: list[str]

    estimated_experience: float | None

    reasons: list[str]

    missing_requirement_groups: list[list[str]] = Field(
        default_factory=list
    )

    missing_optional_skills: list[str] = Field(
        default_factory=list
    )

    other_alternatives: list[str] = Field(
        default_factory=list
    )

    other_missing_skills: list[str] = Field(
        default_factory=list
    )

    skill_source: str = "dictionary_fallback"


class RecommendationResponse(BaseModel):

    user_id: int

    query: str

    candidates_evaluated: int

    excluded_by_experience: int

    total_returned: int

    latency_ms: float

    recommendations: list[RecommendationHit]