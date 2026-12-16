from fastapi import APIRouter
from uuid import UUID
from app.api.deps import DB, Actor, Page
from app.schemas.invite import InviteOut, Send
from app.services import invites

router = APIRouter(tags=["Приглашения"])


@router.post("/trips/{trip_id}/invites", status_code=201, response_model=InviteOut,
             summary="Пригласить в поездку")
def send(db: DB, user: Actor, trip_id: UUID, data: Send):
    """Пример — {"username":"ivan_02"}."""
    return invites.send(db, user, trip_id, data)


@router.get("/trips/{trip_id}/invites", status_code=200, response_model=list[InviteOut],
             summary="Список приглашений поездки")
def outgoing(db: DB, user: Actor, trip_id: UUID, page: Page):
    """Пример — проверьте статус pending у нового приглашения."""
    return invites.outgoing(db, user, trip_id, page)


@router.delete("/trips/{trip_id}/invites/{invite_id}", status_code=204,
             summary="Отозвать приглашение")
def revoke(db: DB, user: Actor, trip_id: UUID, invite_id: UUID):
    """Пример — укажите id отправленного приглашения со статусом pending."""
    return invites.revoke(db, user, trip_id, invite_id)


@router.get("/invites", status_code=200, response_model=list[InviteOut],
             summary="Мои входящие приглашения")
def incoming(db: DB, user: Actor, page: Page):
    """Пример — после входа гостем скопируйте id приглашения."""
    return invites.incoming(db, user, page)


@router.post("/invites/{invite_id}/accept", status_code=200, response_model=InviteOut,
             summary="Принять приглашение")
def accept(db: DB, user: Actor, invite_id: UUID):
    """Пример — укажите id из входящих, чтобы присоединиться."""
    return invites.accept(db, user, invite_id)


@router.post("/invites/{invite_id}/decline", status_code=200, response_model=InviteOut,
             summary="Отклонить приглашение")
def decline(db: DB, user: Actor, invite_id: UUID):
    """Пример — укажите id из входящих, чтобы отказаться."""
    return invites.decline(db, user, invite_id)
