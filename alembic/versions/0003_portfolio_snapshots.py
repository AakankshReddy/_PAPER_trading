"""Add daily portfolio valuation snapshots.

Revision ID: 0003_portfolio_snapshots
Revises: 0002_trading_tables
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_portfolio_snapshots"
down_revision: str | None = "0002_trading_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "portfolio_snapshots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cash", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("equity", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("realized_pnl", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("unrealized_pnl", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("total_return", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column(
            "total_return_percent", sa.Numeric(precision=10, scale=2), nullable=True
        ),
        sa.Column("valuation_available", sa.Boolean(), nullable=False),
        sa.Column("valuation_fresh", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "snapshot_date", name="uq_portfolio_snapshots_user_date"
        ),
    )


def downgrade() -> None:
    op.drop_table("portfolio_snapshots")
