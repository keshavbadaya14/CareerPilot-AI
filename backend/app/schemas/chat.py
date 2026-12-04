from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):

    message: str = Field(
        min_length=2,
        max_length=4000
    )

    thread_id: UUID | None = None


class ToolTrace(BaseModel):

    tool_name: str

    status: str


class JobSource(BaseModel):

    id: int

    title: str

    company: str

    job_url: str


class ChatResponse(BaseModel):

    thread_id: UUID

    answer: str

    tools_used: list[ToolTrace]

    sources: list[JobSource]