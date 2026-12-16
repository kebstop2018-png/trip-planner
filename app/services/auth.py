import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update

from app.core.errors import Unauthorized
from app.core.security import access, digest, dummy_hash, passwords
from app.models.token import RefreshToken
from app.models.user import User
from app.services.transaction import transaction


def issue(db, user):
    raw = secrets.token_urlsafe(48)
    db.add(RefreshToken(user_id=user.id, token_hash=digest(raw),
                        expires_at=datetime.now(UTC) + timedelta(days=7)))
    return dict(access_token=access(user), refresh_token=raw)


def revoke_all(db, uid):
    db.execute(update(RefreshToken).where(
        RefreshToken.user_id == uid, RefreshToken.revoked_at.is_(None)
    ).values(revoked_at=datetime.now(UTC)))


@transaction
def register(db, data):
    user = User(username=data.username.lower(), email=data.email.lower(),
                display_name=data.display_name, password_hash=passwords.hash(data.password))
    db.add(user)
    return user


@transaction
def login(db, data):
    user = db.scalar(select(User).where(User.username == data.username.lower()).with_for_update())
    valid = passwords.verify(data.password, user.password_hash if user else dummy_hash)
    if not user or not valid:
        raise Unauthorized("Неверное имя пользователя или пароль")
    return issue(db, user)


@transaction
def rotate(db, token_hash):
    uid = db.scalar(select(RefreshToken.user_id).where(RefreshToken.token_hash == token_hash))
    if not uid:
        raise Unauthorized()
    user = db.get(User, uid, with_for_update=True)
    row = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if row.revoked_at:
        revoke_all(db, uid)
        return None  # Сохраняем отзыв перед отказом в доступе.
    now = datetime.now(UTC)
    if row.expires_at <= now:
        raise Unauthorized()
    row.revoked_at = now
    return issue(db, user)


def refresh(db, data):
    pair = rotate(db, digest(data.refresh_token))
    if not pair:
        raise Unauthorized()
    return pair


@transaction
def logout(db, user, data):
    db.get(User, user.id, with_for_update=True)
    row = db.scalar(select(RefreshToken).where(
        RefreshToken.token_hash == digest(data.refresh_token), RefreshToken.user_id == user.id))
    if not row:
        raise Unauthorized()
    row.revoked_at = datetime.now(UTC)
