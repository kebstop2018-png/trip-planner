"""Даты и голоса."""
from alembic import op

revision = "004"
down_revision = "003"


def upgrade():
    op.execute("""
        CREATE TABLE date_options (
            id uuid PRIMARY KEY, trip_id uuid NOT NULL REFERENCES trips ON DELETE CASCADE,
            author_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
            start_date date NOT NULL, end_date date NOT NULL CHECK(end_date >= start_date),
            created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(trip_id,start_date,end_date)
        )
    """)
    op.execute("""
        CREATE TABLE date_votes (
            date_option_id uuid REFERENCES date_options ON DELETE CASCADE,
            user_id uuid REFERENCES users ON DELETE CASCADE,
            created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(date_option_id,user_id)
        )
    """)


def downgrade():
    op.drop_table("date_votes")
    op.drop_table("date_options")
