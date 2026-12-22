"""Add user price alerts.

Revision ID: 0004_alerts
Revises: 0003_portfolio_snapshots
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004_alerts"
down_revision: str | None = "0003_portfolio_snapshots"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "alerts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("condition", sa.String(length=5), nullable=False),
        sa.Column("target_price", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("triggered_price", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("triggered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "condition IN ('ABOVE', 'BELOW')", name="ck_alerts_condition_valid"
        ),
        sa.CheckConstraint("target_price > 0", name="ck_alerts_target_positive"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_alerts_triggered_at", "alerts", ["triggered_at"])


def downgrade() -> None:
    op.drop_index("ix_alerts_triggered_at", table_name="alerts")
    op.drop_table("alerts")
