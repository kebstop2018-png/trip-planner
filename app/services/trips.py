from sqlalchemy import select, update

from app.models.invite import Invite

from app.models.trip import Member, Trip
from app.services.access import access, page_of
from app.services.transaction import transaction


@transaction
def create(db, user, data):
    trip = Trip(**data.model_dump())
    db.add(trip)
    db.flush()
    db.add(Member(trip_id=trip.id, user_id=user.id, role="owner"))
    return trip


def mine(db, user, page):
    query = select(Trip).join(Member).where(Member.user_id == user.id).order_by(
        Trip.created_at.desc(), Trip.id)
    return page_of(db, query, page)


def detail(db, user, trip_id):
    return access(db, user, trip_id)[0]


@transaction
def edit(db, user, trip_id, data):
    trip, _ = access(db, user, trip_id, write=True, owner=True)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(trip, field, value)
    if data.status == "cancelled":
        db.execute(update(Invite).filter_by(trip_id=trip_id, status="pending")
                   .values(status="cancelled"))
    return trip


@transaction
def remove(db, user, trip_id):
    trip, _ = access(db, user, trip_id, write=True, owner=True, allow_cancelled=True)
    db.delete(trip)
