from app.core.errors import Unauthorized
from app.core.security import passwords
from app.models.user import User
from app.services.auth import revoke_all
from app.services.transaction import transaction


def profile(db, user):
    return user


@transaction
def edit(db, user, data):
    if data.email:
        user.email = data.email.lower()
    if data.display_name:
        user.display_name = data.display_name
    return user


@transaction
def password(db, user, data):
    db.refresh(user, with_for_update=True)
    if not passwords.verify(data.current_password, user.password_hash):
        raise Unauthorized("Неверный текущий пароль")
    user.password_hash = passwords.hash(data.new_password)
    user.token_version += 1
    revoke_all(db, user.id)
