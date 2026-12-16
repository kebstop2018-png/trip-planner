from sqlalchemy import delete, select

from app.models.date import Option, Vote
from app.models.item import Claim, Item

from app.core.errors import Conflict, NotFound
from app.models.trip import Member
from app.models.user import User
from app.services.access import access
from app.services.transaction import transaction


def listing(db, user, trip_id, page):
    access(db, user, trip_id)
    return db.execute(select(Member.user_id, User.username, User.display_name,
                             Member.role, Member.joined_at).join(User).where(
        Member.trip_id == trip_id).order_by(Member.joined_at, Member.user_id)
        .limit(page[0]).offset(page[1])).mappings().all()


def detach(db, trip_id, user_id):
    member = db.get(Member, (trip_id, user_id))
    if not member:
        raise NotFound()
    if member.role == "owner":
        raise Conflict("Организатор не может покинуть поездку")
    dates = select(Option.id).where(Option.trip_id == trip_id)
    db.execute(delete(Vote).where(Vote.user_id == user_id, Vote.date_option_id.in_(dates)))
    items = select(Item.id).where(Item.trip_id == trip_id)
    db.execute(delete(Claim).where(Claim.user_id == user_id, Claim.item_id.in_(items)))
    db.delete(member)


@transaction
def remove(db, user, trip_id, user_id):
    access(db, user, trip_id, write=True, owner=True)
    detach(db, trip_id, user_id)


@transaction
def leave(db, user, trip_id):
    access(db, user, trip_id, write=True, allow_cancelled=True)
    detach(db, trip_id, user.id)
