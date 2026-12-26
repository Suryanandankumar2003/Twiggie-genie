"""Private, order-derived preference memory and recommendations."""

from fastapi import APIRouter

from app.api.deps import AppSettings, CurrentUser, DbSession, Now
from app.schemas.recommendation import (
    ContextRecommendationsOut,
    MemoryOut,
    MemorySettingsIn,
    RecommendationsOut,
)
from app.services import recommendation_service

router = APIRouter(prefix="/api", tags=["recommendations"])


@router.get("/preferences/memory")
def memory(user: CurrentUser, db: DbSession) -> MemoryOut:
    return recommendation_service.memory(db, user)


@router.patch("/preferences/memory")
def set_memory(body: MemorySettingsIn, user: CurrentUser, db: DbSession) -> MemoryOut:
    return recommendation_service.set_enabled(db, user, body.enabled)


@router.delete("/preferences/memory")
def clear_memory(user: CurrentUser, db: DbSession) -> MemoryOut:
    return recommendation_service.clear(db, user)


@router.get("/recommendations")
def recommendations(
    user: CurrentUser, db: DbSession, settings: AppSettings, now: Now
) -> RecommendationsOut:
    return recommendation_service.recommendations(db, user, settings, now)


@router.get("/recommendations/time")
def time_recommendations(
    user: CurrentUser, db: DbSession, settings: AppSettings, now: Now
) -> ContextRecommendationsOut:
    return recommendation_service.time_recommendations(db, user, settings, now)


@router.get("/recommendations/weather")
def weather_recommendations(
    user: CurrentUser, db: DbSession, settings: AppSettings, now: Now
) -> ContextRecommendationsOut:
    return recommendation_service.weather_recommendations(db, user, settings, now)
