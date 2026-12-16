import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from app.core.config import settings
from app.core.errors import Unauthorized

passwords = PasswordHash.recommended()
dummy_hash = passwords.hash(secrets.token_urlsafe())
key = settings.secret_key.get_secret_value()


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def access(user):
    now = datetime.now(UTC)
    return jwt.encode(dict(sub=str(user.id), iat=now, exp=now + timedelta(minutes=15),
                           type="access", ver=user.token_version), key, algorithm="HS256")


def decode(token):
    try:
        data = jwt.decode(token, key, algorithms=["HS256"],
                          options={"require": ["sub", "iat", "exp", "type", "ver"]})
        if data["type"] != "access":
            raise Unauthorized()
        return UUID(data["sub"]), data["ver"]
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise Unauthorized() from None
