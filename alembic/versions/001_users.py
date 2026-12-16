"""Пользователи и сессии."""
from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""
        CREATE TABLE users (
            id uuid PRIMARY KEY,
            username varchar(32) UNIQUE NOT NULL CHECK (username ~ '^[a-z0-9_]{3,32}$'),
            email varchar(320) UNIQUE NOT NULL CHECK (email = lower(email)),
            display_name varchar(64) NOT NULL,
            password_hash text NOT NULL,
            token_version integer NOT NULL DEFAULT 0,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE refresh_tokens (
            id uuid PRIMARY KEY,
            user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
            token_hash varchar(64) UNIQUE NOT NULL,
            expires_at timestamptz NOT NULL,
            revoked_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)


def downgrade():
    op.drop_table("refresh_tokens")
    op.drop_table("users")
