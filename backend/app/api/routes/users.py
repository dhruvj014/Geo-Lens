from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User, UserInteraction
from app.schemas.user import UserResponse, InteractionCreate, InteractionResponse
from app.services.cache import CacheService, get_redis
from app.services.user_preference import UserPreferenceService
from app.api.dependencies import get_user_preference_service

router = APIRouter(prefix="/users")


@router.get("/", response_model=list[UserResponse])
async def list_users(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User))
    users = result.scalars().all()
    return [
        UserResponse(
            id=u.id,
            username=u.username,
            email=u.email,
            has_preferences=u.preference_vector is not None,
            created_at=u.created_at,
        )
        for u in users
    ]


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        has_preferences=user.preference_vector is not None,
        created_at=user.created_at,
    )


@router.post("/{user_id}/interactions", response_model=InteractionResponse)
async def add_interaction(
    user_id: int,
    interaction: InteractionCreate,
    db: AsyncSession = Depends(get_db),
    pref_svc: UserPreferenceService = Depends(get_user_preference_service),
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    record = UserInteraction(
        user_id=user_id,
        venue_id=interaction.venue_id,
        interaction_type=interaction.interaction_type,
        rating=interaction.rating,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)

    # Recompute and cache preference vector
    vec = await pref_svc.update_stored_vector(db, user_id)
    if vec is not None:
        r = await get_redis()
        cache = CacheService(r)
        await cache.set_user_vector(user_id, vec)

    return record


@router.get("/{user_id}/interactions", response_model=list[InteractionResponse])
async def get_interactions(user_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(UserInteraction).where(UserInteraction.user_id == user_id).order_by(UserInteraction.created_at.desc())
    )
    return result.scalars().all()
