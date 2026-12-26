"""Resolve a delivery pin without saving it or sending account details to Photon."""

import json
import re

import httpx2
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.domain.geography import CITY_RADIUS_KM, City, haversine_km
from app.schemas.fields import reject_control_characters
from app.schemas.profile import AddressLookupIn, AddressSuggestion
from app.services.catalog_service import list_cities

_RADIUS_KM = 0.15
_MAX_BYTES = 64 * 1024


def _delivery_city(db: Session, pin: AddressLookupIn) -> City:
    """Use the same restaurant reference points and radius as profile updates."""
    nearby = []
    for city in list_cities(db).items:
        point = city.reference_point
        if point is not None:
            distance = haversine_km(pin.lat, pin.lng, point.lat, point.lng)
            if distance <= CITY_RADIUS_KM:
                nearby.append((distance, city.name))
    if not nearby:
        raise AppError(
            "This pin is outside our delivery cities. Choose another location.",
            code="address_outside_city",
            status_code=422,
        )
    return min(nearby)[1]


def _photon(pin: AddressLookupIn) -> object:
    # Round the outbound copy only. The customer keeps their original delivery pin.
    params = {
        "lat": round(pin.lat, 4),
        "lon": round(pin.lng, 4),
        "radius": _RADIUS_KM,
        "limit": 5,
        "lang": "en",
    }
    with (
        httpx2.Client(timeout=6) as client,
        client.stream("GET", "https://photon.komoot.io/reverse", params=params) as response,
    ):
        response.raise_for_status()
        data = bytearray()
        for chunk in response.iter_bytes():
            if len(data) + len(chunk) > _MAX_BYTES:
                raise ValueError("Oversized lookup response")
            data.extend(chunk)
        return json.loads(data)


def _text(value: object) -> str | None:
    if not isinstance(value, str) or len(value) > 100 or "<" in value or ">" in value:
        return None
    try:
        return reject_control_characters(value).strip() or None
    except ValueError:
        return None


def _suggestion(city: City, pin: AddressLookupIn, data: object) -> AddressSuggestion:
    """Prefer a nearby street. Never combine different features or guess a flat number."""
    features = data.get("features") if isinstance(data, dict) else None
    if not isinstance(features, list):
        return AddressSuggestion(city=city)

    candidates = []
    for feature in features[:5]:
        if not isinstance(feature, dict):
            continue
        props = feature.get("properties")
        geometry = feature.get("geometry")
        if not isinstance(props, dict) or props.get("countrycode") != "IN":
            continue
        coords = geometry.get("coordinates") if isinstance(geometry, dict) else None
        if not isinstance(coords, list) or len(coords) != 2:
            continue
        try:
            point = AddressLookupIn(lng=coords[0], lat=coords[1])
        except ValueError:
            continue
        distance = haversine_km(pin.lat, pin.lng, point.lat, point.lng)
        if distance > _RADIUS_KM:
            continue

        street = _text(props.get("street"))
        if not street and props.get("type") == "street":
            street = _text(props.get("name"))
        area = _text(props.get("locality")) or _text(props.get("district"))
        postcode = _text(props.get("postcode"))
        if postcode and not re.fullmatch(r"[1-9][0-9]{5}", postcode):
            postcode = None
        if street or area or postcode:
            suggestion = AddressSuggestion(city=city, line1=street, line2=area, pincode=postcode)
            candidates.append((street is None, distance, suggestion))

    if not candidates:
        return AddressSuggestion(city=city)
    return min(candidates, key=lambda candidate: candidate[:2])[2]


def suggest(db: Session, pin: AddressLookupIn, settings: Settings) -> AddressSuggestion:
    city = _delivery_city(db, pin)
    if settings.address_lookup_provider == "photon":
        try:
            return _suggestion(city, pin, _photon(pin))
        except (httpx2.HTTPError, ValueError, RecursionError):
            # Provider failures must not prevent the user from entering their address.
            pass
    return AddressSuggestion(city=city)
