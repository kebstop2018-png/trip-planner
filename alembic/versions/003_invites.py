"""Приглашения."""
from alembic import op

revision = "003"
down_revision = "002"


def upgrade():
    op.execute("""
        CREATE TABLE invites (
            id uuid PRIMARY KEY, trip_id uuid NOT NULL REFERENCES trips ON DELETE CASCADE,
            inviter_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
            invitee_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
            status text NOT NULL CHECK(status IN ('pending','accepted','declined','cancelled')),
            expires_at timestamptz NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
            responded_at timestamptz
        )
    """)
    op.execute("""
        CREATE UNIQUE INDEX pending_invite ON invites(trip_id, invitee_id) WHERE status='pending'
    """)


def downgrade():
    op.drop_table("invites")
