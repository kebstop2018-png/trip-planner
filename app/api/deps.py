from typing import Annotated

from fastapi import Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.errors import Unauthorized
from app.core.security import decode
from app.db.session import SessionLocal
from app.models.user import User


def session():
    with SessionLocal() as db:
        yield db


DB = Annotated[Session, Depends(session)]
Bearer = Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]


def current(db: DB, credentials: Bearer):
    if not credentials:
        raise Unauthorized()
    uid, version = decode(credentials.credentials)
    user = db.get(User, uid)
    if not user or user.token_version != version:
        raise Unauthorized()
    return user


Actor = Annotated[User, Depends(current)]


def pagination(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0, le=10000)):
    return limit, offset


Page = Annotated[tuple[int, int], Depends(pagination)]
