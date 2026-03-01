"""Net worth tables — asset_types, assets, asset_snapshots + seed asset_types.

Revision ID: 002
Revises: 001
Create Date: 2024-01-01 00:01:00
"""

import uuid
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# System-defined asset types seeded on migration.
# Users cannot create or modify these rows.
SYSTEM_ASSET_TYPES = [
    # cash
    {"name": "Savings Account",  "category": "cash",       "icon": "🏦"},
    {"name": "Current Account",  "category": "cash",       "icon": "🏦"},
    {"name": "Cash in Hand",     "category": "cash",       "icon": "💵"},
    {"name": "Wallet",           "category": "cash",       "icon": "👛"},
    # investment
    {"name": "Mutual Funds",     "category": "investment", "icon": "📈"},
    {"name": "Stocks",           "category": "investment", "icon": "📊"},
    {"name": "Fixed Deposit",    "category": "investment", "icon": "🔒"},
    {"name": "Bonds",            "category": "investment", "icon": "📄"},
    {"name": "Crypto",           "category": "investment", "icon": "₿"},
    # retirement
    {"name": "PPF",              "category": "retirement", "icon": "🏛️"},
    {"name": "EPF",              "category": "retirement", "icon": "🏛️"},
    {"name": "NPS",              "category": "retirement", "icon": "🏛️"},
    # physical
    {"name": "Gold",             "category": "physical",   "icon": "🥇"},
    {"name": "Real Estate",      "category": "physical",   "icon": "🏠"},
    {"name": "Vehicle",          "category": "physical",   "icon": "🚗"},
    # other
    {"name": "Other",            "category": "other",      "icon": "📦"},
]


def upgrade() -> None:
    """Create net worth tables and seed asset types."""
    # --- asset_types ---
    op.create_table(
        "asset_types",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("icon", sa.String(10), nullable=False, server_default="📦"),
        sa.Column(
            "category",
            sa.Enum(
                "cash",
                "investment",
                "retirement",
                "physical",
                "other",
                name="assetcategory",
            ),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_asset_types_name"),
    )

    # --- assets ---
    op.create_table(
        "assets",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("asset_type_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["asset_type_id"], ["asset_types.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_assets_user_id", "assets", ["user_id"])

    # --- asset_snapshots ---
    op.create_table(
        "asset_snapshots",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("asset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("value", sa.Numeric(14, 2), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_asset_snapshots_asset_id", "asset_snapshots", ["asset_id"])
    op.create_index("ix_asset_snapshots_user_id", "asset_snapshots", ["user_id"])

    # Seed system asset types
    asset_types_table = sa.table(
        "asset_types",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("name", sa.String),
        sa.column("icon", sa.String),
        sa.column("category", sa.String),
        sa.column("is_active", sa.Boolean),
    )
    op.bulk_insert(
        asset_types_table,
        [
            {
                "id": uuid.uuid4(),
                "name": row["name"],
                "icon": row["icon"],
                "category": row["category"],
                "is_active": True,
            }
            for row in SYSTEM_ASSET_TYPES
        ],
    )


def downgrade() -> None:
    """Drop net worth tables in reverse dependency order."""
    op.drop_index("ix_asset_snapshots_user_id", table_name="asset_snapshots")
    op.drop_index("ix_asset_snapshots_asset_id", table_name="asset_snapshots")
    op.drop_table("asset_snapshots")
    op.drop_index("ix_assets_user_id", table_name="assets")
    op.drop_table("assets")
    op.drop_table("asset_types")
    op.execute("DROP TYPE IF EXISTS assetcategory")
