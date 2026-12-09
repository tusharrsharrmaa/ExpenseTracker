"""Safe initial migration for Expense Tracker.

Revision ID: de97fdae0c8a
Revises:
"""

from alembic import op
import sqlalchemy as sa


# Revision identifiers
revision = "de97fdae0c8a"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:

    # ==========================================
    # EXPENSES: ADD NEW COLUMNS
    # ==========================================

    op.add_column(
        "expenses",
        sa.Column("note", sa.String(255), nullable=True)
    )

    op.add_column(
        "expenses",
        sa.Column("created_at", sa.DateTime(), nullable=True)
    )

    op.add_column(
        "expenses",
        sa.Column("updated_at", sa.DateTime(), nullable=True)
    )

    # ==========================================
    # BACKFILL EXISTING EXPENSE RECORDS
    # ==========================================

    op.execute(
        sa.text("""
            UPDATE expenses
            SET created_at = CURRENT_TIMESTAMP
            WHERE created_at IS NULL
        """)
    )

    op.execute(
        sa.text("""
            UPDATE expenses
            SET updated_at = CURRENT_TIMESTAMP
            WHERE updated_at IS NULL
        """)
    )

    # ==========================================
    # MAKE NEW COLUMNS NOT NULL
    # ==========================================

    op.alter_column(
        "expenses",
        "created_at",
        existing_type=sa.DateTime(),
        nullable=False
    )

    op.alter_column(
        "expenses",
        "updated_at",
        existing_type=sa.DateTime(),
        nullable=False
    )

    # ==========================================
    # UPDATE EXISTING EXPENSE COLUMNS
    # ==========================================

    op.alter_column(
        "expenses",
        "amount",
        existing_type=sa.Float(),
        type_=sa.Numeric(15, 2),
        existing_nullable=False
    )

    op.alter_column(
        "expenses",
        "category",
        existing_type=sa.String(100),
        type_=sa.String(50),
        existing_nullable=False
    )

    op.alter_column(
        "expenses",
        "expense_date",
        existing_type=sa.Date(),
        nullable=False
    )

    # ==========================================
    # UPDATE SESSIONS TABLE
    # ==========================================

    op.alter_column(
        "sessions",
        "created_at",
        existing_type=sa.DateTime(),
        nullable=False
    )

    op.alter_column(
        "sessions",
        "is_revoked",
        existing_type=sa.Boolean(),
        nullable=False
    )


def downgrade() -> None:

    # ==========================================
    # REVERT SESSIONS
    # ==========================================

    op.alter_column(
        "sessions",
        "is_revoked",
        existing_type=sa.Boolean(),
        nullable=True
    )

    op.alter_column(
        "sessions",
        "created_at",
        existing_type=sa.DateTime(),
        nullable=True
    )

    # ==========================================
    # REVERT EXPENSES
    # ==========================================

    op.alter_column(
        "expenses",
        "expense_date",
        existing_type=sa.Date(),
        nullable=True
    )

    op.alter_column(
        "expenses",
        "category",
        existing_type=sa.String(50),
        type_=sa.String(100),
        existing_nullable=False
    )

    op.alter_column(
        "expenses",
        "amount",
        existing_type=sa.Numeric(15, 2),
        type_=sa.Float(),
        existing_nullable=False
    )

    # Remove columns added by this migration
    op.drop_column("expenses", "updated_at")
    op.drop_column("expenses", "created_at")
    op.drop_column("expenses", "note")