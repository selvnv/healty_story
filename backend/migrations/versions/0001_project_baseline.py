"""Create the initial migration baseline.

Revision ID: 0001_project_baseline
Revises:
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0001_project_baseline"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # The first domain tables will be introduced in the next implementation step.
    pass


def downgrade() -> None:
    pass
