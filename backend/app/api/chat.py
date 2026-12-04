import logging

from fastapi import (
    APIRouter,
    HTTPException
)

from langgraph.errors import (
    GraphRecursionError
)

from app.db.session import SessionLocal

from app.models.user import User

from app.schemas.chat import (
    ChatRequest,
    ChatResponse
)

from app.agents.graph import run_agent


logger = logging.getLogger(__name__)


router = APIRouter(

    prefix="/chat",

    tags=["CareerPilot Agent"]
)


@router.post(

    "/{user_id}",

    response_model=ChatResponse
)
def chat_with_agent(

    user_id: int,

    request: ChatRequest
):

    if len(request.message.strip()) < 2:

        raise HTTPException(

            status_code=422,

            detail="Message is too short"
        )

    with SessionLocal() as db:

        user = db.get(
            User,
            user_id
        )

        if user is None:

            raise HTTPException(

                status_code=404,

                detail="User not found"
            )

    try:

        return run_agent(

            user_id=user_id,

            message=request.message.strip(),

            thread_id=(

                str(request.thread_id)

                if request.thread_id

                else None
            )
        )

    except GraphRecursionError as exc:

        raise HTTPException(

            status_code=422,

            detail=(
                "Agent execution limit reached. "
                "Try a more specific request."
            )

        ) from exc

    except Exception as exc:

        logger.warning(
            "Agent execution failed: %s",
            type(exc).__name__
        )

        raise HTTPException(

            status_code=503,

            detail=(
                "CareerPilot agent could not complete "
                "the request. Please retry."
            )

        ) from exc