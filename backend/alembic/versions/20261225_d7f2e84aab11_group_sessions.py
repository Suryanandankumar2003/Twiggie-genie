"""Invite-only group ordering sessions.

Revision ID: d7f2e84aab11
Revises: a41c0f6b72de
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d7f2e84aab11"
down_revision: str | Sequence[str] | None = "a41c0f6b72de"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "group_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "owner_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("invite_digest", sa.String(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("budget_paise", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("restaurant_id", sa.String(10), sa.ForeignKey("restaurants.id")),
        sa.Column(
            "prepared_cart_id",
            sa.Uuid(),
            sa.ForeignKey("carts.id", ondelete="SET NULL"),
            unique=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("budget_paise > 0", name=op.f("ck_group_sessions_budget_positive")),
        sa.CheckConstraint(
            "status IN ('open', 'prepared')", name=op.f("ck_group_sessions_status_valid")
        ),
    )
    op.create_index("ix_group_sessions_owner_id", "group_sessions", ["owner_id"])
    op.create_table(
        "group_members",
        sa.Column(
            "group_id",
            sa.Uuid(),
            sa.ForeignKey("group_sessions.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "group_lines",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "group_id",
            sa.Uuid(),
            sa.ForeignKey("group_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("dish_id", sa.String(10), sa.ForeignKey("dishes.id"), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.CheckConstraint("quantity BETWEEN 1 AND 50", name=op.f("ck_group_lines_quantity_range")),
        sa.UniqueConstraint(
            "group_id", "user_id", "dish_id", name=op.f("uq_group_lines_group_id_user_id_dish_id")
        ),
    )


def downgrade() -> None:
    op.drop_table("group_lines")
    op.drop_table("group_members")
    op.drop_index("ix_group_sessions_owner_id", table_name="group_sessions")
    op.drop_table("group_sessions")
