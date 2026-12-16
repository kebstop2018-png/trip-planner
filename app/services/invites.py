from datetime import UTC, datetime, timedelta
from sqlalchemy import select

from app.core.errors import Conflict, NotFound
from app.models.invite import Invite
from app.models.trip import Member
from app.models.user import User
from app.services.access import access, active, lock_trip, nested, page_of
from app.services.transaction import transaction


def expired(row):
    return row.status == "pending" and row.expires_at <= datetime.now(UTC)


def pending(row):
    if expired(row):
        raise Conflict("Срок приглашения истёк", "invite_expired")
    if row.status != "pending":
        raise Conflict("Приглашение уже закрыто")


def listing(db, condition, page):
    query = select(Invite).where(condition).order_by(Invite.created_at.desc(), Invite.id)
    return [dict(vars(row), status="expired") if expired(row) else row
            for row in page_of(db, query, page)]


def incoming(db, user, page):
    return listing(db, Invite.invitee_id == user.id, page)


def outgoing(db, user, trip_id, page):
    access(db, user, trip_id, owner=True)
    return listing(db, Invite.trip_id == trip_id, page)


@transaction
def send(db, user, trip_id, data):
    access(db, user, trip_id, write=True, owner=True)
    uid = db.scalar(select(User.id).where(User.username == data.username.lower()))
    if not uid:
        raise NotFound()
    if db.get(Member, (trip_id, uid)):
        raise Conflict("Пользователь уже в группе")
    previous = db.scalar(select(Invite).filter_by(
        trip_id=trip_id, invitee_id=uid, status="pending"))
    if previous:
        if not expired(previous):
            raise Conflict("Приглашение уже отправлено")
        previous.status = "cancelled"
        db.flush()
    row = Invite(trip_id=trip_id, inviter_id=user.id, invitee_id=uid,
                 expires_at=datetime.now(UTC) + timedelta(days=7))
    db.add(row)
    return row


@transaction
def revoke(db, user, trip_id, invite_id):
    access(db, user, trip_id, write=True, owner=True)
    row = nested(db, Invite, trip_id, invite_id)
    pending(row)
    row.status = "cancelled"


@transaction
def respond(db, user, invite_id, status):
    # До блокировки узнаём только адрес поездки. Состояние читаем после неё.
    trip_id = db.scalar(select(Invite.trip_id).filter_by(id=invite_id, invitee_id=user.id))
    if not trip_id:
        raise NotFound()
    trip = lock_trip(db, trip_id)
    row = nested(db, Invite, trip_id, invite_id)
    if row.invitee_id != user.id:
        raise NotFound()
    active(trip)
    pending(row)
    if status == "accepted":
        db.add(Member(trip_id=trip_id, user_id=user.id, role="participant"))
    row.status = status
    row.responded_at = datetime.now(UTC)
    return row


def accept(db, user, invite_id):
    return respond(db, user, invite_id, "accepted")


def decline(db, user, invite_id):
    return respond(db, user, invite_id, "declined")
