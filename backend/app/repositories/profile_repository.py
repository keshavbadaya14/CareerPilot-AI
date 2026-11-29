from sqlalchemy import func

from sqlalchemy.dialects.postgresql import insert

from sqlalchemy.orm import Session

from app.models.profile import UserProfile

from app.schemas.profile import (
    ProfileInput,
    ProfileResponse
)


def save_profile(
    db: Session,
    user_id: int,
    profile: ProfileInput
) -> ProfileResponse:

    skills = sorted({
        skill.strip()
        for skill in profile.skills
        if skill.strip()
    }, key=str.lower)

    if not skills:

        raise ValueError(
            "At least one valid skill is required"
        )

    stmt = insert(UserProfile).values(

        user_id=user_id,

        skills=skills,

        experience_years=profile.experience_years,

        education=profile.education,

        preferences=(
            profile.preferences.model_dump()
        )
    )

    stmt = stmt.on_conflict_do_update(

        index_elements=["user_id"],

        set_={

            "skills": stmt.excluded.skills,

            "experience_years": (
                stmt.excluded.experience_years
            ),

            "education": stmt.excluded.education,

            "preferences": (
                stmt.excluded.preferences
            ),

            "updated_at": func.now()
        }
    )

    db.execute(stmt)

    db.commit()

    return get_profile(db, user_id)


def get_profile(
    db: Session,
    user_id: int
) -> ProfileResponse | None:

    profile = db.get(
        UserProfile,
        user_id
    )

    if profile is None:
        return None

    return ProfileResponse(

        user_id=profile.user_id,

        skills=profile.skills,

        experience_years=(
            profile.experience_years
        ),

        education=profile.education,

        preferences=(
            profile.preferences or {}
        )
    )