from fastapi import APIRouter
from app.api.deps import DB, Actor
from app.schemas.user import Edit, Change, Profile
from app.services import users

router = APIRouter(tags=["Профиль"])


@router.get("/users/me", status_code=200, response_model=Profile,
             summary="Посмотреть профиль")
def profile(db: DB, user: Actor):
    """Пример – после входа проверьте свой username."""
    return users.profile(db, user)


@router.patch("/users/me", status_code=200, response_model=Profile,
             summary="Изменить профиль")
def edit(db: DB, user: Actor, data: Edit):
    """Пример – {"display_name":"Аня"}."""
    return users.edit(db, user, data)


@router.put("/users/me/password", status_code=204,
             summary="Сменить пароль")
def password(db: DB, user: Actor, data: Change):
    """Пример – передайте текущий и новый пароли, затем войдите снова."""
    return users.password(db, user, data)
