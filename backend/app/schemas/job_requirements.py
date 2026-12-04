from typing import Literal

from pydantic import BaseModel, Field


class SkillGroup(BaseModel):

    alternatives: list[str] = Field(
        min_length=1
    )

    evidence: str


class JobRequirements(BaseModel):

    required_groups: list[SkillGroup]

    optional_skills: list[str]

    mentioned_skills: list[str]

    minimum_experience_years: float | None

    work_mode: Literal[
        "remote",
        "onsite",
        "hybrid"
    ] | None