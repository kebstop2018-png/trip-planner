from fastapi import APIRouter
from uuid import UUID
from app.api.deps import DB, Actor, Page
from app.schemas.date import DateOut, Proposal
from app.schemas.trip import TripOut
from app.services import dates

router = APIRouter(tags=["Даты и голоса"])


@router.post("/trips/{trip_id}/dates", status_code=201, response_model=DateOut,
             summary="Предложить даты")
def propose(db: DB, user: Actor, trip_id: UUID, data: Proposal):
    """Пример – {"start_date":"2030-06-10","end_date":"2030-06-12"}."""
    return dates.propose(db, user, trip_id, data)


@router.get("/trips/{trip_id}/dates", status_code=200, response_model=list[DateOut],
             summary="Даты и голоса")
def listing(db: DB, user: Actor, trip_id: UUID, page: Page):
    """Пример – список votes показывает, кто поддержал вариант."""
    return dates.listing(db, user, trip_id, page)


@router.delete("/trips/{trip_id}/dates/{date_id}", status_code=204,
             summary="Удалить вариант")
def remove(db: DB, user: Actor, trip_id: UUID, date_id: UUID):
    """Пример – укажите id своего неутверждённого варианта."""
    return dates.remove(db, user, trip_id, date_id)


@router.put("/trips/{trip_id}/dates/{date_id}/vote", status_code=200, response_model=DateOut,
             summary="Проголосовать")
def vote(db: DB, user: Actor, trip_id: UUID, date_id: UUID):
    """Пример – повторите запрос с тем же date_id – голос останется один."""
    return dates.vote(db, user, trip_id, date_id)


@router.delete("/trips/{trip_id}/dates/{date_id}/vote", status_code=204,
             summary="Снять свой голос")
def unvote(db: DB, user: Actor, trip_id: UUID, date_id: UUID):
    """Пример – укажите date_id варианта, за который голосовали."""
    return dates.unvote(db, user, trip_id, date_id)


@router.post("/trips/{trip_id}/dates/{date_id}/select", status_code=200, response_model=TripOut,
             summary="Утвердить даты")
def choose(db: DB, user: Actor, trip_id: UUID, date_id: UUID):
    """Начало поездки допускается с сегодняшнего дня по UTC. Если дата уже прошла, вернётся 409."""
    return dates.choose(db, user, trip_id, date_id)
