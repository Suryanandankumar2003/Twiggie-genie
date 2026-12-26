"""Authenticated invitation-only group ordering endpoints."""

from uuid import UUID

from fastapi import APIRouter

from app.api.deps import AppSettings, CurrentUser, DbSession, Now
from app.schemas.group import (
    AddGroupItemIn,
    CreatedGroupOut,
    CreateGroupIn,
    GroupOut,
    JoinGroupIn,
    PreparedGroupOut,
)
from app.services import group_service

router = APIRouter(prefix="/api/groups", tags=["groups"])


@router.post("", status_code=201)
def create_group(
    body: CreateGroupIn, user: CurrentUser, db: DbSession, settings: AppSettings, now: Now
) -> CreatedGroupOut:
    return group_service.create(db, user, body, settings, now)


@router.post("/{group_id}/join")
def join_group(
    group_id: UUID,
    body: JoinGroupIn,
    user: CurrentUser,
    db: DbSession,
    settings: AppSettings,
    now: Now,
) -> GroupOut:
    return group_service.join(db, user, group_id, body, settings, now)


@router.get("/{group_id}")
def view_group(group_id: UUID, user: CurrentUser, db: DbSession, settings: AppSettings) -> GroupOut:
    return group_service.view(db, user, group_id, settings)


@router.post("/{group_id}/items")
def add_group_item(
    group_id: UUID,
    body: AddGroupItemIn,
    user: CurrentUser,
    db: DbSession,
    settings: AppSettings,
    now: Now,
) -> GroupOut:
    return group_service.add_item(db, user, group_id, body, settings, now)


@router.post("/{group_id}/prepare")
def prepare_group(
    group_id: UUID, user: CurrentUser, db: DbSession, settings: AppSettings, now: Now
) -> PreparedGroupOut:
    return group_service.prepare(db, user, group_id, settings, now)
