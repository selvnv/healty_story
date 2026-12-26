"""Add daily mood and physical-state journal entries.

Revision ID: 0004_journal
Revises: 0003_profile_weight
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_journal"
down_revision: Union[str, None] = "0003_profile_weight"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "daily_entries",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("entry_date", sa.Date(), nullable=False),
        sa.Column("mood", sa.Integer(), nullable=False),
        sa.Column("physical_state", sa.Integer(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("mood >= 1 AND mood <= 4", name="ck_daily_entries_mood_range"),
        sa.CheckConstraint(
            "physical_state >= 1 AND physical_state <= 4",
            name="ck_daily_entries_physical_state_range",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "entry_date", name="uq_daily_entries_user_entry_date"),
    )


def downgrade() -> None:
    op.drop_table("daily_entries")
