from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from sqlalchemy.orm import Session

from app.db.session import get_db

from app.repositories.profile_repository import (
    get_profile
)

from app.schemas.recommendation import (
    RecommendationRequest,
    RecommendationResponse
)

from app.services.recommendation import (
    recommend_jobs
)


router = APIRouter(

    prefix="/recommendations",

    tags=["Recommendations"]
)


@router.post(

    "/{user_id}",

    response_model=RecommendationResponse
)
def get_recommendations(

    user_id: int,

    request: RecommendationRequest,

    db: Session = Depends(get_db)
):

    profile = get_profile(
        db,
        user_id
    )

    if profile is None:

        raise HTTPException(

            status_code=404,

            detail=(
                "Create a candidate profile "
                "before requesting recommendations"
            )
        )

    return recommend_jobs(

        db=db,

        profile=profile,

        request=request
    )