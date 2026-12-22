"""Add starting cash, holdings projection, and append-only trades.

Revision ID: 0002_trading_tables
Revises: 0001_create_users
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002_trading_tables"
down_revision: str | None = "0001_create_users"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "initial_cash",
            sa.Numeric(precision=14, scale=2),
            server_default="100000.00",
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_users_initial_cash_nonnegative", "users", "initial_cash >= 0"
    )
    op.alter_column("users", "initial_cash", server_default=None)

    op.create_table(
        "holdings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("avg_price", sa.Numeric(precision=20, scale=8), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("quantity > 0", name="ck_holdings_quantity_positive"),
        sa.CheckConstraint("avg_price >= 0", name="ck_holdings_avg_price_nonnegative"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "symbol", name="uq_holdings_user_symbol"),
    )

    op.create_table(
        "trades",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=36), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("side", sa.String(length=4), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("price", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("gross_value", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("brokerage", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("stt", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column(
            "exchange_charges", sa.Numeric(precision=14, scale=2), nullable=False
        ),
        sa.Column("sebi_charges", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("stamp_duty", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("gst", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("charges", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("realized_pnl", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("strategy_tag", sa.String(length=80), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("side IN ('BUY', 'SELL')", name="ck_trades_side_valid"),
        sa.CheckConstraint("quantity > 0", name="ck_trades_quantity_positive"),
        sa.CheckConstraint("price > 0", name="ck_trades_price_positive"),
        sa.CheckConstraint("charges >= 0", name="ck_trades_charges_nonnegative"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "idempotency_key", name="uq_trades_user_idempotency_key"
        ),
    )
    op.create_index("ix_trades_user_id_created_at", "trades", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_trades_user_id_created_at", table_name="trades")
    op.drop_table("trades")
    op.drop_table("holdings")
    op.drop_constraint("ck_users_initial_cash_nonnegative", "users", type_="check")
    op.drop_column("users", "initial_cash")
