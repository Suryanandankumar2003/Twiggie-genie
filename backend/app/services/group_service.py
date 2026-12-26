"""Private group carts. All food checks are repeated when the owner prepares checkout."""

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.db.session import begin_change
from app.domain.eta import Coordinates, distance_km
from app.domain.money import decimal_rupees_to_paise, paise_to_rupees
from app.domain.pricing import PriceLine, price_cart
from app.models import Cart, CartItem, Dish, GroupLine, GroupMember, GroupSession, Restaurant, User
from app.models.enums import CartStatus
from app.schemas.catalog import LocationParams
from app.schemas.group import (
    AddGroupItemIn,
    CreatedGroupOut,
    CreateGroupIn,
    GroupLineOut,
    GroupOut,
    JoinGroupIn,
    PreparedGroupOut,
)
from app.schemas.order import PreviewOrderIn
from app.services import catalog_service, order_service, profile_service
from app.utils.time import to_ist


class GroupError(AppError):
    def __init__(self, code: str, message: str, status: int = 422) -> None:
        super().__init__(message, code=code, status_code=status)


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _group(
    session: Session, group_id: uuid.UUID, user_id: uuid.UUID, *, lock: bool = False
) -> GroupSession:
    query = select(GroupSession).where(GroupSession.id == group_id)
    group = session.scalar(query.with_for_update() if lock else query)
    if group is None or session.get(GroupMember, (group_id, user_id)) is None:
        raise GroupError("group_not_found", "Group not found.", 404)
    return group


def _open(group: GroupSession, now: datetime) -> None:
    if group.status != "open" or group.expires_at <= now:
        raise GroupError("group_closed", "This group no longer accepts changes.", 409)


def _address(user: User):
    address = profile_service.default_address(user)
    if address is None or user.profile is None or user.profile.city != address.city:
        raise GroupError("delivery_address_required", "Set a delivery address in your city first.")
    return address


def _safe_dish(
    session: Session, user: User, dish_id: str, settings: Settings, now: datetime
) -> Dish:
    detail = catalog_service.get_dish(session, user, dish_id, LocationParams(), settings, now)
    if detail.reasons or not detail.restaurant.availability.accepting_orders:
        raise GroupError(
            "dish_not_permitted",
            "This dish does not meet a participant's current food, budget, "
            "location or availability rules.",
        )
    dish = session.get(Dish, dish_id)
    if dish is None:
        raise GroupError("dish_not_found", "Dish not found.", 404)
    return dish


def _total(
    session: Session, group: GroupSession, settings: Settings, quantities: dict[str, int]
) -> int:
    if not quantities:
        return 0
    owner = session.get(User, group.owner_id)
    address = _address(owner)
    restaurant = session.get(Restaurant, group.restaurant_id)
    if restaurant is None or restaurant.city != address.city:
        raise GroupError(
            "outside_delivery_city", "This restaurant does not deliver to the owner's address."
        )
    distance = distance_km(
        Coordinates(address.lat, address.lng), Coordinates(restaurant.lat, restaurant.lng)
    )
    lines = [
        PriceLine(session.get(Dish, dish_id).price_paise, qty)
        for dish_id, qty in quantities.items()
    ]
    return price_cart(lines, distance, catalog_service.fee_policy(settings)).total_paise


def _quantities(session: Session, group: GroupSession) -> dict[str, int]:
    quantities: dict[str, int] = {}
    for line in session.scalars(select(GroupLine).where(GroupLine.group_id == group.id)):
        quantities[line.dish_id] = quantities.get(line.dish_id, 0) + line.quantity
    return quantities


def _out(session: Session, group: GroupSession, user: User, settings: Settings) -> GroupOut:
    lines = list(
        session.scalars(
            select(GroupLine).where(GroupLine.group_id == group.id).order_by(GroupLine.id)
        )
    )
    quantities = _quantities(session, group)
    return GroupOut(
        id=group.id,
        owner_id=group.owner_id,
        is_owner=group.owner_id == user.id,
        status=group.status,
        restaurant_id=group.restaurant_id,
        expires_at=to_ist(group.expires_at),
        budget=paise_to_rupees(group.budget_paise),
        total=paise_to_rupees(_total(session, group, settings, quantities)),
        members=list(
            session.scalars(select(GroupMember.user_id).where(GroupMember.group_id == group.id))
        ),
        lines=[
            GroupLineOut(
                dish_id=line.dish_id,
                dish_name=session.get(Dish, line.dish_id).name,
                added_by_user_id=line.user_id,
                quantity=line.quantity,
                unit_price=paise_to_rupees(session.get(Dish, line.dish_id).price_paise),
            )
            for line in lines
        ],
    )


def create(
    session: Session, user: User, body: CreateGroupIn, settings: Settings, now: datetime
) -> CreatedGroupOut:
    begin_change(session)
    user = session.get(User, user.id)
    _address(user)
    amount = decimal_rupees_to_paise(body.max_total)
    profile_budget = user.profile.default_budget_paise
    if profile_budget is not None and amount > profile_budget:
        raise GroupError(
            "budget_exceeded", "The group limit cannot exceed your current profile budget."
        )
    token = secrets.token_urlsafe(32)
    group = GroupSession(
        owner_id=user.id,
        invite_digest=_digest(token),
        expires_at=now + timedelta(hours=1),
        budget_paise=amount,
        status="open",
    )
    session.add(group)
    session.flush()
    session.add(GroupMember(group_id=group.id, user_id=user.id, joined_at=now))
    session.commit()
    view = _out(session, group, user, settings)
    return CreatedGroupOut(
        **view.model_dump(),
        invite_url=f"{settings.frontend_url.rstrip('/')}/groups/{group.id}?invite={token}",
    )


def join(
    session: Session,
    user: User,
    group_id: uuid.UUID,
    body: JoinGroupIn,
    settings: Settings,
    now: datetime,
) -> GroupOut:
    begin_change(session)
    group = session.scalar(
        select(GroupSession).where(GroupSession.id == group_id).with_for_update()
    )
    if group is None or not secrets.compare_digest(_digest(body.invite_token), group.invite_digest):
        raise GroupError("group_not_found", "Group not found.", 404)
    _open(group, now)
    owner = session.get(User, group.owner_id)
    participant = session.get(User, user.id)
    if _address(participant).city != _address(owner).city:
        raise GroupError("outside_delivery_city", "You must be in the owner's delivery city.")
    if session.get(GroupMember, (group.id, user.id)) is None:
        session.add(GroupMember(group_id=group.id, user_id=user.id, joined_at=now))
    session.commit()
    return _out(session, group, participant, settings)


def view(session: Session, user: User, group_id: uuid.UUID, settings: Settings) -> GroupOut:
    return _out(session, _group(session, group_id, user.id), user, settings)


def add_item(
    session: Session,
    user: User,
    group_id: uuid.UUID,
    body: AddGroupItemIn,
    settings: Settings,
    now: datetime,
) -> GroupOut:
    begin_change(session)
    group = _group(session, group_id, user.id, lock=True)
    _open(group, now)
    owner = session.get(User, group.owner_id)
    participant = session.get(User, user.id)
    dish = _safe_dish(session, participant, body.dish_id, settings, now)
    _safe_dish(session, owner, body.dish_id, settings, now)
    if group.restaurant_id is not None and dish.restaurant_id != group.restaurant_id:
        raise GroupError(
            "group_restaurant_conflict", "All group items must come from one restaurant.", 409
        )
    group.restaurant_id = dish.restaurant_id
    quantities = _quantities(session, group)
    quantities[dish.id] = quantities.get(dish.id, 0) + body.quantity
    if quantities[dish.id] > 50:
        raise GroupError("quantity_exceeded", "A dish cannot exceed 50 portions in one order.")
    total = _total(session, group, settings, quantities)
    if total > group.budget_paise:
        raise GroupError(
            "group_budget_exceeded",
            "The payable group total would exceed the owner's group budget.",
        )
    line = session.scalar(
        select(GroupLine).where(
            GroupLine.group_id == group.id,
            GroupLine.user_id == user.id,
            GroupLine.dish_id == dish.id,
        )
    )
    if line is None:
        session.add(
            GroupLine(group_id=group.id, user_id=user.id, dish_id=dish.id, quantity=body.quantity)
        )
    else:
        line.quantity += body.quantity
    session.commit()
    return _out(session, group, participant, settings)


def prepare(
    session: Session, user: User, group_id: uuid.UUID, settings: Settings, now: datetime
) -> PreparedGroupOut:
    begin_change(session)
    group = _group(session, group_id, user.id, lock=True)
    if group.owner_id != user.id:
        raise GroupError("group_owner_required", "Only the group owner can prepare checkout.", 403)
    if group.expires_at <= now:
        raise GroupError("group_closed", "This group has expired.", 409)
    lines = list(session.scalars(select(GroupLine).where(GroupLine.group_id == group.id)))
    if not lines:
        raise GroupError("group_empty", "Add a dish before checkout.")
    owner = session.get(User, user.id)
    for line in lines:
        _safe_dish(session, session.get(User, line.user_id), line.dish_id, settings, now)
        _safe_dish(session, owner, line.dish_id, settings, now)
    quantities = _quantities(session, group)
    total = _total(session, group, settings, quantities)
    if total > group.budget_paise or (
        owner.profile.default_budget_paise is not None
        and total > owner.profile.default_budget_paise
    ):
        raise GroupError(
            "group_budget_exceeded", "The payable group total exceeds a current budget."
        )
    cart = session.scalar(
        select(Cart)
        .where(Cart.user_id == user.id, Cart.status == CartStatus.ACTIVE)
        .with_for_update()
    )
    if group.status == "prepared":
        cart_quantities = {item.dish_id: item.quantity for item in cart.items} if cart else {}
        if cart is None or group.prepared_cart_id != cart.id or cart_quantities != quantities:
            raise GroupError("group_cart_changed", "The group cart changed after preparation.", 409)
    else:
        _open(group, now)
        if cart is not None and cart.items:
            raise GroupError(
                "cart_not_empty", "Empty your personal cart before preparing this group.", 409
            )
        if cart is None:
            cart = Cart(
                user_id=user.id, status=CartStatus.ACTIVE, restaurant_id=group.restaurant_id
            )
            session.add(cart)
        else:
            cart.restaurant_id = group.restaurant_id
        session.flush()
        for dish_id, qty in quantities.items():
            cart.items.append(
                CartItem(
                    dish_id=dish_id,
                    restaurant_id=group.restaurant_id,
                    quantity=qty,
                    added_by_user_id=user.id,
                )
            )
        group.prepared_cart_id = cart.id
        group.status = "prepared"
    session.commit()
    preview = order_service.preview_order(
        session, owner, PreviewOrderIn(max_total=Decimal(group.budget_paise) / 100), settings, now
    )
    return PreparedGroupOut(group=_out(session, group, owner, settings), preview=preview)


def ensure_prepared_cart(session: Session, cart: Cart, settings: Settings, now: datetime) -> None:
    """Called by every normal preview and placement for a cart prepared by a group."""
    group = session.scalar(select(GroupSession).where(GroupSession.prepared_cart_id == cart.id))
    if group is None:
        return
    if group.status != "prepared" or group.expires_at <= now:
        raise GroupError("group_closed", "The group has expired. Its order cannot be placed.", 409)
    quantities = _quantities(session, group)
    if {item.dish_id: item.quantity for item in cart.items} != quantities:
        raise GroupError("group_cart_changed", "The group cart changed after preparation.", 409)
    for line in session.scalars(select(GroupLine).where(GroupLine.group_id == group.id)):
        participant = session.get(User, line.user_id)
        if participant is None:
            raise GroupError("group_member_missing", "A participant is unavailable.", 409)
        _safe_dish(session, participant, line.dish_id, settings, now)
    if _total(session, group, settings, quantities) > group.budget_paise:
        raise GroupError("group_budget_exceeded", "The group total exceeds its budget.")
