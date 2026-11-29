from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from sqlalchemy.orm import Session

from app.db.session import get_db

from app.models.user import User

from app.schemas.profile import (
    ProfileInput,
    ProfileResponse
)

from app.repositories.profile_repository import (
    get_profile,
    save_profile
)


router = APIRouter(

    prefix="/users",

    tags=["Users"]
)


@router.put(

    "/{user_id}/profile",

    response_model=ProfileResponse
)
def update_user_profile(

    user_id: int,

    profile: ProfileInput,

    db: Session = Depends(get_db)
):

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

        return save_profile(

            db,

            user_id,

            profile
        )

    except ValueError as exc:

        raise HTTPException(

            status_code=422,

            detail=str(exc)

        ) from exc


@router.get(

    "/{user_id}/profile",

    response_model=ProfileResponse
)
def get_user_profile(

    user_id: int,

    db: Session = Depends(get_db)
):

    profile = get_profile(

        db,

        user_id
    )

    if profile is None:

        raise HTTPException(

            status_code=404,

            detail="Candidate profile not found"
        )

    return profile