from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.health import router as health_router

from app.api.jobs import router as jobs_router

from app.api.users import (
    router as users_router
)

from app.api.resumes import (
    router as resumes_router
)

from app.api.recommendations import (
    router as recommendations_router
)

from app.api.chat import router as chat_router

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "An agentic AI-powered job search "
        "and recommendation platform."
    ),
    version="0.1.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


app.include_router(
    health_router,
    prefix="/api/v1"
)

app.include_router(
    jobs_router,
    prefix="/api/v1"
)

app.include_router(

    users_router,

    prefix="/api/v1"
)

app.include_router(

    resumes_router,

    prefix="/api/v1"
)

app.include_router(

    recommendations_router,

    prefix="/api/v1"
)

app.include_router(
    chat_router,
    prefix="/api/v1"
)

@app.get("/", tags=["Root"])
def root():

    return {
        "message": "Welcome to CareerPilot AI",
        "version": "0.1.0",
        "docs": "/docs"
    }