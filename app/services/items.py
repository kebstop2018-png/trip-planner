from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.errors import Conflict
from app.models.item import Claim, Item
from app.services.access import access, author_or_owner, nested, page_of
from app.services.transaction import transaction


def describe(row):
    taken = sum(mark.quantity for mark in row.claims)
    return dict(id=row.id, trip_id=row.trip_id, author_id=row.author_id, name=row.name,
                quantity=row.quantity, created_at=row.created_at, claims=row.claims,
                remaining=row.quantity - taken)


def listing(db, user, trip_id, page):
    access(db, user, trip_id)
    query = select(Item).filter_by(trip_id=trip_id).options(selectinload(Item.claims))
    return [describe(row) for row in page_of(db, query.order_by(Item.created_at, Item.id), page)]


@transaction
def create(db, user, trip_id, data):
    access(db, user, trip_id, write=True)
    row = Item(trip_id=trip_id, author_id=user.id, **data.model_dump())
    db.add(row)
    db.flush()
    return describe(row)


@transaction
def edit(db, user, trip_id, item_id, data):
    _, member = access(db, user, trip_id, write=True)
    row = nested(db, Item, trip_id, item_id)
    author_or_owner(member, row)
    if data.quantity is not None and data.quantity < sum(mark.quantity for mark in row.claims):
        raise Conflict("Уже взято больше указанного количества")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(row, field, value)
    return describe(row)


@transaction
def remove(db, user, trip_id, item_id):
    _, member = access(db, user, trip_id, write=True)
    row = nested(db, Item, trip_id, item_id)
    author_or_owner(member, row)
    db.delete(row)


@transaction
def claim(db, user, trip_id, item_id, data):
    access(db, user, trip_id, write=True)
    row = nested(db, Item, trip_id, item_id)
    others = sum(mark.quantity for mark in row.claims if mark.user_id != user.id)
    if data.quantity > row.quantity - others:
        raise Conflict("Нельзя взять больше остатка")
    mark = db.get(Claim, (item_id, user.id))
    if mark:
        mark.quantity = data.quantity
    else:
        db.add(Claim(item_id=item_id, user_id=user.id, quantity=data.quantity))
    db.flush()
    db.refresh(row, ["claims"])
    return describe(row)


@transaction
def release(db, user, trip_id, item_id):
    access(db, user, trip_id, write=True)
    nested(db, Item, trip_id, item_id)
    mark = db.get(Claim, (item_id, user.id))
    if mark:
        db.delete(mark)
