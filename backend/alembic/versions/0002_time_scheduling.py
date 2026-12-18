"""add time scheduling tables and reminder settings

Revision ID: 0002_time_scheduling
Revises: 0001_initial
Create Date: 2026-12-18 00:00:00
"""

from collections.abc import Sequence
from alembic import op
import sqlalchemy as sa

revision: str = "0002_time_scheduling"
down_revision: str | Sequence[str] | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("events") as batch_op:
        batch_op.add_column(
            sa.Column(
                "start_reminder_minutes",
                sa.Integer(),
                nullable=False,
                server_default="15",
            )
        )
        batch_op.add_column(sa.Column("time_window_start_date", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("time_window_end_date", sa.Date(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "time_selection_status",
                sa.String(length=16),
                nullable=False,
                server_default="collecting",
            )
        )

    op.create_table(
        "time_availabilities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_time_availabilities_event_id", "time_availabilities", ["event_id"], unique=False)
    op.create_index("ix_time_availabilities_user_id", "time_availabilities", ["user_id"], unique=False)
    op.create_index(
        "ix_time_availabilities_event_user",
        "time_availabilities",
        ["event_id", "user_id"],
        unique=False,
    )

    op.create_table(
        "time_poll_options",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("available_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_time_poll_options_event_id", "time_poll_options", ["event_id"], unique=False)

    op.create_table(
        "time_poll_votes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("option_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["option_id"], ["time_poll_options.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id", "user_id", name="uq_time_poll_votes_event_user"),
    )
    op.create_index("ix_time_poll_votes_event_id", "time_poll_votes", ["event_id"], unique=False)
    op.create_index("ix_time_poll_votes_user_id", "time_poll_votes", ["user_id"], unique=False)
    op.create_index("ix_time_poll_votes_option_id", "time_poll_votes", ["option_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_time_poll_votes_option_id", table_name="time_poll_votes")
    op.drop_index("ix_time_poll_votes_user_id", table_name="time_poll_votes")
    op.drop_index("ix_time_poll_votes_event_id", table_name="time_poll_votes")
    op.drop_table("time_poll_votes")
    op.drop_index("ix_time_poll_options_event_id", table_name="time_poll_options")
    op.drop_table("time_poll_options")
    op.drop_index("ix_time_availabilities_event_user", table_name="time_availabilities")
    op.drop_index("ix_time_availabilities_user_id", table_name="time_availabilities")
    op.drop_index("ix_time_availabilities_event_id", table_name="time_availabilities")
    op.drop_table("time_availabilities")
    with op.batch_alter_table("events") as batch_op:
        batch_op.drop_column("time_selection_status")
        batch_op.drop_column("time_window_end_date")
        batch_op.drop_column("time_window_start_date")
        batch_op.drop_column("start_reminder_minutes")
