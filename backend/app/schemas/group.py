"""Strict group invitation, contribution and checkout shapes."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.cart import DishIdIn, QuantityIn
from app.schemas.fields import BudgetIn
from app.schemas.order import OrderPreviewOut


class CreateGroupIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    max_total: BudgetIn


class JoinGroupIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    invite_token: str = Field(min_length=40, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")


class AddGroupItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dish_id: DishIdIn
    quantity: QuantityIn = 1


class GroupLineOut(BaseModel):
    dish_id: str
    dish_name: str
    added_by_user_id: UUID
    quantity: int
    unit_price: float


class GroupOut(BaseModel):
    id: UUID
    owner_id: UUID
    is_owner: bool
    status: Literal["open", "prepared"]
    restaurant_id: str | None
    expires_at: datetime
    budget: float
    total: float
    members: list[UUID]
    lines: list[GroupLineOut]


class CreatedGroupOut(GroupOut):
    invite_url: str


class PreparedGroupOut(BaseModel):
    group: GroupOut
    preview: OrderPreviewOut
