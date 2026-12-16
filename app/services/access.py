from sqlalchemy import select

from app.core.errors import Conflict, Forbidden, NotFound
from app.models.trip import Member, Trip


def lock_trip(db, trip_id):
    trip = db.get(Trip, trip_id, with_for_update=True, populate_existing=True)
    if not trip:
        raise NotFound()
    return trip


def active(trip):
    if trip.status == "cancelled":
        raise Conflict("Поездка отменена")


def access(db, user, trip_id, *, write=False, owner=False, allow_cancelled=False):
    trip = lock_trip(db, trip_id) if write else db.get(Trip, trip_id)
    member = db.get(Member, (trip_id, user.id))
    if not trip or not member:
        raise NotFound()
    if write and not allow_cancelled:
        active(trip)
    if owner and member.role != "owner":
        raise Forbidden()
    return trip, member


def nested(db, model, trip_id, object_id):
    row = db.scalar(select(model).where(model.trip_id == trip_id, model.id == object_id))
    if not row:
        raise NotFound()
    return row


def author_or_owner(member, row):
    if member.role != "owner" and member.user_id != row.author_id:
        raise Forbidden()


def page_of(db, query, page):
    limit, offset = page
    return db.scalars(query.limit(limit).offset(offset)).all()
