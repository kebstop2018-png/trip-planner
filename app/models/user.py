from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Record


class User(Record, Base):
    __tablename__ = "users"
    username: Mapped[str] = mapped_column(unique=True)
    email: Mapped[str] = mapped_column(unique=True)
    display_name: Mapped[str]
    password_hash: Mapped[str]
    token_version: Mapped[int] = mapped_column(default=0)
