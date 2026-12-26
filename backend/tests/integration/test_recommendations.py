"""Order memory is private and current safety rules still control suggestions."""

import httpx2
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.dietary import Diet
from app.domain.geography import City
from app.models import UserAllergen
from app.models.enums import Allergen, VegType
from app.schemas.catalog import LocationParams
from app.services.catalog_service import get_dish
from app.services.recommendation_service import (
    clear,
    memory,
    recommendations,
    set_enabled,
    time_recommendations,
    weather_recommendations,
)
from app.utils.time import utc_now
from tests.db_factory import add_address, add_catalog, add_dish, add_order, add_profile, add_user


def test_memory_uses_only_own_orders_and_can_be_disabled_or_cleared(db_session: Session) -> None:
    _restaurant, _other, _dairy, safe, _meat = add_catalog(db_session)
    mine = add_user(db_session)
    add_profile(db_session, mine, diet=Diet.VEG, city=City.BENGALURU, default_budget_paise=50_000)
    add_address(db_session, mine, is_default=True)
    another = add_user(db_session)
    add_profile(db_session, another, diet=Diet.VEG, city=City.BENGALURU)
    add_order(db_session, another, [(safe, 3)])
    assert memory(db_session, mine).dishes == []

    add_order(db_session, mine, [(safe, 2)])
    assert memory(db_session, mine).dishes[0].times_ordered == 2
    settings = Settings(_env_file=None, enforce_opening_hours=False)
    detail = get_dish(db_session, mine, safe.id, LocationParams(), settings, utc_now())
    assert not detail.reasons, detail.reasons
    assert detail.restaurant.availability.accepting_orders, detail.restaurant.availability
    assert detail.total_for_one is not None, detail.applied_filters
    found = recommendations(db_session, mine, settings, utc_now())
    assert [item.dish.id for item in found.items] == [safe.id], found.message

    assert not set_enabled(db_session, mine, False).enabled
    assert recommendations(db_session, mine, settings, utc_now()).items == []
    set_enabled(db_session, mine, True)
    assert clear(db_session, mine).dishes == []
    assert recommendations(db_session, mine, settings, utc_now()).items == []


def test_current_allergen_and_budget_override_old_orders(db_session: Session) -> None:
    _restaurant, _other, dairy, safe, _meat = add_catalog(db_session)
    user = add_user(db_session)
    profile = add_profile(db_session, user, diet=Diet.VEG, city=City.BENGALURU)
    add_address(db_session, user, is_default=True)
    add_order(db_session, user, [(dairy, 2)])
    add_order(db_session, user, [(safe, 1)])
    settings = Settings(_env_file=None, enforce_opening_hours=False)
    profile.allergen_rows.append(UserAllergen(allergen=Allergen.DAIRY))
    profile.default_budget_paise = 20_000
    db_session.flush()
    ids = [item.dish.id for item in recommendations(db_session, user, settings, utc_now()).items]
    assert dairy.id not in ids
    assert safe.id in ids


def test_personal_recommendations_show_a_canonical_dish_once(db_session: Session) -> None:
    _restaurant, other_restaurant, first, second, third = add_catalog(db_session)
    other_restaurant.city = City.BENGALURU
    other_restaurant.lat = 12.97
    other_restaurant.lng = 77.59
    for dish in (first, second, third):
        dish.name = "Golgappa"
        dish.base_name = "Golgappa"
        dish.veg_type = VegType.VEG
        dish.price_paise = 12_000

    user = add_user(db_session)
    add_profile(db_session, user, diet=Diet.VEG, city=City.BENGALURU)
    add_address(db_session, user, is_default=True)
    add_order(db_session, user, [(first, 2)])
    add_order(db_session, user, [(second, 1)])
    add_order(db_session, user, [(third, 1)])

    result = recommendations(
        db_session,
        user,
        Settings(_env_file=None, enforce_opening_hours=False),
        utc_now(),
    )

    assert [item.dish.base_name for item in result.items] == ["Golgappa"]
    assert result.items[0].dish.id == first.id


def test_time_and_weather_use_current_safe_catalogue(db_session: Session) -> None:
    _restaurant, other, dairy, safe, _meat = add_catalog(db_session)
    other.city = City.BENGALURU
    other.lat = 12.97
    other.lng = 77.59
    dairy.name = "Dairy Rice"
    dairy.base_name = "Dairy Rice"
    safe.name = "Plain Rice"
    safe.base_name = "Plain Rice"
    duplicate = add_dish(
        db_session,
        "D0004",
        "R002",
        name="Plain Rice",
        base_name="Plain Rice",
        price_paise=12_000,
    )
    user = add_user(db_session)
    profile = add_profile(db_session, user, diet=Diet.VEG, city=City.BENGALURU)
    add_address(db_session, user, is_default=True)
    profile.allergen_rows.append(UserAllergen(allergen=Allergen.DAIRY))
    db_session.flush()
    settings = Settings(_env_file=None, enforce_opening_hours=False)
    from tests.catalog_support import ist

    meal = time_recommendations(db_session, user, settings, ist(13, 0))
    assert meal.context == "lunch"
    assert [item.dish.id for item in meal.items] == [safe.id]
    assert duplicate.id not in [item.dish.id for item in meal.items]

    def sunny(request: httpx2.Request) -> httpx2.Response:
        assert request.url.params["latitude"] == "12.97"
        assert request.url.params["longitude"] == "77.59"
        return httpx2.Response(
            200,
            json={
                "current": {"temperature_2m": 33, "precipitation": 0, "time": "2026-12-22T13:00"}
            },
        )

    with httpx2.Client(transport=httpx2.MockTransport(sunny)) as client:
        result = weather_recommendations(db_session, user, settings, ist(13, 0), client)
    assert result.context == "hot"
    assert result.source == "Open-Meteo"
    assert result.items == []  # no safe lassi or salad exists in this fixture


def test_weather_unavailable_is_not_invented(db_session: Session) -> None:
    add_catalog(db_session)
    user = add_user(db_session)
    add_profile(db_session, user, diet=Diet.VEG, city=City.BENGALURU)
    add_address(db_session, user, is_default=True)
    settings = Settings(_env_file=None)
    with httpx2.Client(
        transport=httpx2.MockTransport(lambda _request: httpx2.Response(503))
    ) as client:
        result = weather_recommendations(db_session, user, settings, utc_now(), client)
    assert result.context == "unavailable"
    assert result.source is None
    assert result.items == []
