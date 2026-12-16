from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.errors import Conflict
from app.models.date import Option, Vote
from app.services.access import access, author_or_owner, nested, page_of
from app.services.transaction import transaction


@transaction
def propose(db, user, trip_id, data):
    access(db, user, trip_id, write=True)
    row = Option(trip_id=trip_id, author_id=user.id, **data.model_dump())
    db.add(row)
    return row


def listing(db, user, trip_id, page):
    access(db, user, trip_id)
    query = select(Option).filter_by(trip_id=trip_id).options(selectinload(Option.votes))
    return page_of(db, query.order_by(Option.start_date, Option.id), page)


@transaction
def remove(db, user, trip_id, date_id):
    trip, member = access(db, user, trip_id, write=True)
    row = nested(db, Option, trip_id, date_id)
    author_or_owner(member, row)
    if (trip.start_date, trip.end_date) == (row.start_date, row.end_date):
        raise Conflict("Утверждённые даты удалить нельзя")
    db.delete(row)


@transaction
def vote(db, user, trip_id, date_id):
    access(db, user, trip_id, write=True)
    row = nested(db, Option, trip_id, date_id)
    if not db.get(Vote, (date_id, user.id)):
        db.add(Vote(date_option_id=date_id, user_id=user.id))
    db.flush()
    db.refresh(row, ["votes"])
    return row


@transaction
def unvote(db, user, trip_id, date_id):
    access(db, user, trip_id, write=True)
    nested(db, Option, trip_id, date_id)
    row = db.get(Vote, (date_id, user.id))
    if row:
        db.delete(row)


@transaction
def choose(db, user, trip_id, date_id):
    trip, _ = access(db, user, trip_id, write=True, owner=True)
    row = nested(db, Option, trip_id, date_id)
    if row.start_date < datetime.now(UTC).date():
        raise Conflict("Дата начала уже прошла. Выберите другой вариант")
    trip.start_date, trip.end_date = row.start_date, row.end_date
    trip.status = "confirmed"
    return trip
