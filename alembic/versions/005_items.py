"""Вещи и отметки."""
from alembic import op

revision = "005"
down_revision = "004"


def upgrade():
    op.execute("""
        CREATE TABLE items (
            id uuid PRIMARY KEY, trip_id uuid NOT NULL REFERENCES trips ON DELETE CASCADE,
            author_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
            name varchar(100) NOT NULL, quantity integer NOT NULL CHECK(quantity BETWEEN 1 AND 1000),
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE item_claims (
            item_id uuid REFERENCES items ON DELETE CASCADE,
            user_id uuid REFERENCES users ON DELETE CASCADE,
            quantity integer NOT NULL CHECK(quantity >= 1), PRIMARY KEY(item_id,user_id)
        )
    """)


def downgrade():
    op.drop_table("item_claims")
    op.drop_table("items")
