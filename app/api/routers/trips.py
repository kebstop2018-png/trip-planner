from fastapi import APIRouter
from uuid import UUID
from app.api.deps import DB, Actor, Page
from app.schemas.trip import Create, Edit, TripOut
from app.services import trips

router = APIRouter(tags=["Поездки"])


@router.post("/trips", status_code=201, response_model=TripOut,
             summary="Создать поездку")
def create(db: DB, user: Actor, data: Create):
    """Пример — {"title":"Выходные","destination":"Алтай"}."""
    return trips.create(db, user, data)


@router.get("/trips", status_code=200, response_model=list[TripOut],
             summary="Мои поездки")
def mine(db: DB, user: Actor, page: Page):
    """Пример — limit=5 покажет пять последних поездок."""
    return trips.mine(db, user, page)


@router.get("/trips/{trip_id}", status_code=200, response_model=TripOut,
             summary="Посмотреть поездку")
def detail(db: DB, user: Actor, trip_id: UUID):
    """Пример — вставьте id из списка своих поездок."""
    return trips.detail(db, user, trip_id)


@router.patch("/trips/{trip_id}", status_code=200, response_model=TripOut,
             summary="Изменить или отменить поездку")
def edit(db: DB, user: Actor, trip_id: UUID, data: Edit):
    """Пример — {"status":"cancelled"} необратимо отменяет поездку."""
    return trips.edit(db, user, trip_id, data)


@router.delete("/trips/{trip_id}", status_code=204,
             summary="Удалить поездку")
def remove(db: DB, user: Actor, trip_id: UUID):
    """Пример — укажите id ненужной поездки вместе со всеми её данными."""
    return trips.remove(db, user, trip_id)
