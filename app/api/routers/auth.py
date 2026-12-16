from fastapi import APIRouter, Request
from app.core.ratelimit import limiter
from app.api.deps import DB, Actor
from app.schemas.auth import Register, Login, Refresh, Pair
from app.schemas.user import Profile
from app.services import auth

router = APIRouter(tags=["Вход"])


@router.post("/auth/register", status_code=201, response_model=Profile,
             summary="Зарегистрироваться")
@limiter.limit("10/minute")
def register(request: Request, db: DB, data: Register):
    """Пример — создайте anna_01 с почтой anna@example.org и паролем от 8 символов."""
    return auth.register(db, data)


@router.post("/auth/login", status_code=200, response_model=Pair,
             summary="Войти")
@limiter.limit("10/minute")
def login(request: Request, db: DB, data: Login):
    """Пример — укажите anna_01 и свой пароль, затем скопируйте access_token в Authorize."""
    return auth.login(db, data)


@router.post("/auth/refresh", status_code=200, response_model=Pair,
             summary="Обновить пару токенов")
def refresh(db: DB, data: Refresh):
    """Пример — передайте последний refresh_token из ответа на вход."""
    return auth.refresh(db, data)


@router.post("/auth/logout", status_code=204,
             summary="Выйти")
def logout(db: DB, user: Actor, data: Refresh):
    """Пример — передайте refresh_token текущего сеанса."""
    return auth.logout(db, user, data)
