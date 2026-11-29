from pydantic import BaseModel, Field


class ExtractedResume(BaseModel):

    skills: list[str]

    experience_years: float | None

    education: str | None

    summary: str


class UserPreferences(BaseModel):

    preferred_roles: list[str] = Field(
        default_factory=list
    )

    location: str | None = None

    work_mode: str | None = None

    job_type: str | None = None


class ProfileInput(BaseModel):

    skills: list[str] = Field(
        min_length=1,
        max_length=100
    )

    experience_years: float = Field(
        ge=0,
        le=60
    )

    education: str | None = None

    preferences: UserPreferences = Field(
        default_factory=UserPreferences
    )


class ProfileResponse(ProfileInput):

    user_id: int