from datetime import date, datetime
from uuid import UUID

from sqlalchemy import ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, Record


class Vote(Base):
    __tablename__ = "date_votes"
    date_option_id: Mapped[UUID] = mapped_column(
        ForeignKey("date_options.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Option(Record, Base):
    __tablename__ = "date_options"
    trip_id: Mapped[UUID] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"))
    author_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    start_date: Mapped[date]
    end_date: Mapped[date]
    votes: Mapped[list[Vote]] = relationship(viewonly=True, order_by=Vote.user_id)
