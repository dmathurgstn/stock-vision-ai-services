"""initial mysql database foundation

Revision ID: a822596b429e
Revises:
Create Date: 2026-08-01 19:02:36.238993
"""

from collections.abc import Sequence

revision: str = "a822596b429e"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply the migration."""
    pass


def downgrade() -> None:
    """Revert the migration."""
    pass
