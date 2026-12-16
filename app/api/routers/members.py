from fastapi import APIRouter
from uuid import UUID
from app.api.deps import DB, Actor, Page
from app.schemas.member import MemberOut
from app.services import members

router = APIRouter(tags=["Участники"])


@router.get("/trips/{trip_id}/members", status_code=200, response_model=list[MemberOut],
             summary="Посмотреть участников")
def listing(db: DB, user: Actor, trip_id: UUID, page: Page):
    """Пример – укажите id поездки, чтобы узнать user_id участника."""
    return members.listing(db, user, trip_id, page)


@router.delete("/trips/{trip_id}/members/{user_id}", status_code=204,
             summary="Исключить участника")
def remove(db: DB, user: Actor, trip_id: UUID, user_id: UUID):
    """Пример – вставьте user_id участника из списка группы."""
    return members.remove(db, user, trip_id, user_id)


@router.post("/trips/{trip_id}/leave", status_code=204,
             summary="Выйти из поездки")
def leave(db: DB, user: Actor, trip_id: UUID):
    """Пример – после входа участником укажите id поездки."""
    return members.leave(db, user, trip_id)
