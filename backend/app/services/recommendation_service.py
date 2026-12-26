"""Preferences are read from real orders; current safety rules decide every suggestion.

The JSON profile field stores only opt-in settings and the last clear time. It
never stores a permission to ignore a changed diet, allergen or budget.
"""

from collections import Counter
from datetime import datetime, timedelta

import httpx2
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.session import begin_change
from app.models import Order, Restaurant, User
from app.models.enums import OrderStatus
from app.schemas.catalog import DishSearchParams, LocationParams
from app.schemas.recommendation import (
    ContextRecommendationsOut,
    Favourite,
    MemoryOut,
    Recommendation,
    RecommendationsOut,
)
from app.services import catalog_service
from app.services.profile_service import default_address
from app.utils.time import to_ist, utc_now


def _settings(user: User) -> dict:
    return (user.profile.preferences or {}).get("memory", {}) if user.profile else {}


def _history(session: Session, user: User) -> tuple[Counter[str], Counter[str]]:
    settings = _settings(user)
    if not settings.get("enabled", True):
        return Counter(), Counter()
    cutoff = settings.get("cleared_at")
    query = (
        select(Order)
        .where(Order.user_id == user.id, Order.status != OrderStatus.CANCELLED)
        .order_by(Order.placed_at.desc())
    )
    if cutoff:
        query = query.where(Order.placed_at > datetime.fromisoformat(cutoff))
    dishes: Counter[str] = Counter()
    cuisines: Counter[str] = Counter()
    for order in session.scalars(query):
        restaurant = session.get(Restaurant, order.restaurant_id)
        for item in order.items:
            dishes[item.dish_id] += item.quantity
            if restaurant:
                cuisines[restaurant.cuisine] += item.quantity
    return dishes, cuisines


def memory(session: Session, user: User) -> MemoryOut:
    dishes, cuisines = _history(session, user)
    names = {item.dish_id: item.dish_name for order in user.orders for item in order.items}
    return MemoryOut(
        enabled=_settings(user).get("enabled", True),
        dishes=[
            Favourite(name=names.get(code, code), times_ordered=count)
            for code, count in dishes.most_common(5)
        ],
        cuisines=[
            Favourite(name=name, times_ordered=count) for name, count in cuisines.most_common(5)
        ],
    )


def set_enabled(session: Session, user: User, enabled: bool) -> MemoryOut:
    try:
        begin_change(session)
        values = dict(user.profile.preferences or {})
        values["memory"] = {**_settings(user), "enabled": enabled}
        user.profile.preferences = values
        session.commit()
    except Exception:
        session.rollback()
        raise
    return memory(session, user)


def clear(session: Session, user: User) -> MemoryOut:
    try:
        begin_change(session)
        values = dict(user.profile.preferences or {})
        values["memory"] = {**_settings(user), "cleared_at": utc_now().isoformat()}
        user.profile.preferences = values
        session.commit()
    except Exception:
        session.rollback()
        raise
    return memory(session, user)


def recommendations(
    session: Session, user: User, settings: Settings, now: datetime
) -> RecommendationsOut:
    dishes, _ = _history(session, user)
    if not dishes:
        return RecommendationsOut(items=[], message="Order history has no remembered dishes yet.")
    items: list[Recommendation] = []
    seen_foods: set[str] = set()
    for dish_id, count in dishes.most_common(20):
        dish = catalog_service.get_dish(session, user, dish_id, LocationParams(), settings, now)
        if dish.reasons or not dish.restaurant.availability.accepting_orders:
            continue
        if user.profile.city != dish.restaurant.city or dish.total_for_one is None:
            continue
        food_key = dish.base_name.casefold().strip()
        if food_key in seen_foods:
            continue
        seen_foods.add(food_key)
        items.append(
            Recommendation(
                dish=dish, reason=f"You ordered this {count} time{'s' if count != 1 else ''}."
            )
        )
        if len(items) == 5:
            break
    return RecommendationsOut(
        items=items,
        message=None
        if items
        else "Your past dishes are unavailable under your current food rules or location.",
    )


_MEAL_WORDS = {
    "breakfast": ("idli", "dosa", "poha", "upma"),
    "lunch": ("thali", "rice", "biryani"),
    "snacks": ("samosa", "chaat", "sandwich"),
    "dinner": ("curry", "biryani", "roti"),
}


def _safe_search(
    session: Session,
    user: User,
    settings: Settings,
    now: datetime,
    words: tuple[str, ...],
    reason: str,
) -> list[Recommendation]:
    found: list[Recommendation] = []
    seen_foods: set[str] = set()
    for word in words:
        page = catalog_service.search_dishes(
            session, user, DishSearchParams(q=word, limit=5), settings, now
        )
        for dish in page.items:
            food_key = dish.base_name.casefold().strip()
            if food_key not in seen_foods:
                found.append(Recommendation(dish=dish, reason=reason))
                seen_foods.add(food_key)
                if len(found) == 5:
                    return found
    return found


def time_recommendations(
    session: Session, user: User, settings: Settings, now: datetime
) -> ContextRecommendationsOut:
    hour = to_ist(now).hour
    meal = (
        "breakfast"
        if 5 <= hour < 11
        else "lunch"
        if 11 <= hour < 16
        else "snacks"
        if 16 <= hour < 19
        else "dinner"
    )
    items = _safe_search(
        session, user, settings, now, _MEAL_WORDS[meal], f"Available for {meal} now."
    )
    return ContextRecommendationsOut(
        context=meal,
        items=items,
        message=None if items else f"No safe {meal} dishes are available in your city right now.",
    )


def weather_recommendations(
    session: Session,
    user: User,
    settings: Settings,
    now: datetime,
    http_client: httpx2.Client | None = None,
) -> ContextRecommendationsOut:
    if settings.weather_provider == "disabled":
        return ContextRecommendationsOut(
            context="unavailable", items=[], message="Weather suggestions are disabled."
        )
    address = default_address(user)
    if address is None:
        return ContextRecommendationsOut(
            context="unavailable",
            items=[],
            message="Set a delivery address for local weather suggestions.",
        )
    try:
        if http_client is None:
            with httpx2.Client(timeout=4) as client:
                response = client.get(
                    "https://api.open-meteo.com/v1/forecast",
                    params={
                        "latitude": address.lat,
                        "longitude": address.lng,
                        "current": "temperature_2m,precipitation,weather_code",
                        "timezone": "Asia/Kolkata",
                    },
                )
        else:
            response = http_client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": address.lat,
                    "longitude": address.lng,
                    "current": "temperature_2m,precipitation,weather_code",
                    "timezone": "Asia/Kolkata",
                },
            )
        response.raise_for_status()
        current = response.json()["current"]
        temperature = float(current["temperature_2m"])
        rain = float(current["precipitation"])
        observed = str(current["time"])
        if not (-50 <= temperature <= 60 and 0 <= rain <= 500):
            raise ValueError("Invalid weather values")
        observed_time = datetime.fromisoformat(observed).replace(tzinfo=to_ist(now).tzinfo)
        if not -timedelta(minutes=15) <= now - observed_time <= timedelta(hours=2):
            raise ValueError("Stale weather values")
    except (httpx2.HTTPError, KeyError, ValueError, TypeError):
        return ContextRecommendationsOut(
            context="unavailable", items=[], message="Live weather is unavailable right now."
        )
    context = (
        "rainy"
        if rain > 0
        else "hot"
        if temperature >= 30
        else "cool"
        if temperature <= 18
        else "mild"
    )
    words = (
        ("soup", "chai")
        if context in ("rainy", "cool")
        else ("lassi", "salad")
        if context == "hot"
        else ("chaat", "sandwich")
    )
    items = _safe_search(
        session, user, settings, now, words, f"Suggested for {context} weather reported locally."
    )
    return ContextRecommendationsOut(
        context=context,
        observed_at=observed,
        source="Open-Meteo",
        items=items,
        message=None if items else "No safe matching dishes are available right now.",
    )
