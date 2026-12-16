"""Поездки и состав группы."""
from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("""
        CREATE TABLE trips (
            id uuid PRIMARY KEY, title varchar(100) NOT NULL, destination varchar(100) NOT NULL,
            description varchar(1000) NOT NULL DEFAULT '',
            status text NOT NULL CHECK(status IN ('planning','confirmed','cancelled')),
            start_date date, end_date date,
            created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE trip_members (
            trip_id uuid REFERENCES trips ON DELETE CASCADE,
            user_id uuid REFERENCES users ON DELETE CASCADE,
            role text NOT NULL CHECK(role IN ('owner','participant')),
            joined_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY(trip_id,user_id)
        )
    """)
    op.execute("""
        CREATE UNIQUE INDEX one_owner ON trip_members(trip_id) WHERE role='owner'
    """)


def downgrade():
    op.drop_table("trip_members")
    op.drop_table("trips")
