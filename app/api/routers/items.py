from fastapi import APIRouter
from uuid import UUID
from app.api.deps import DB, Actor, Page
from app.schemas.item import Create, Edit, ItemOut, Take
from app.services import items

router = APIRouter(tags=["Вещи"])


@router.post("/trips/{trip_id}/items", status_code=201, response_model=ItemOut,
             summary="Добавить вещь")
def create(db: DB, user: Actor, trip_id: UUID, data: Create):
    """Пример – {"name":"Вода","quantity":5}."""
    return items.create(db, user, trip_id, data)


@router.get("/trips/{trip_id}/items", status_code=200, response_model=list[ItemOut],
             summary="Посмотреть вещи и остатки")
def listing(db: DB, user: Actor, trip_id: UUID, page: Page):
    """Пример – remaining равен 2, если из пяти бутылок взяли три."""
    return items.listing(db, user, trip_id, page)


@router.patch("/trips/{trip_id}/items/{item_id}", status_code=200, response_model=ItemOut,
             summary="Изменить вещь")
def edit(db: DB, user: Actor, trip_id: UUID, item_id: UUID, data: Edit):
    """Пример – {"quantity":6} изменит общее количество."""
    return items.edit(db, user, trip_id, item_id, data)


@router.delete("/trips/{trip_id}/items/{item_id}", status_code=204,
             summary="Удалить вещь")
def remove(db: DB, user: Actor, trip_id: UUID, item_id: UUID):
    """Автор или организатор удаляет вещь вместе со всеми отметками участников о ней."""
    return items.remove(db, user, trip_id, item_id)


@router.put("/trips/{trip_id}/items/{item_id}/claim", status_code=200, response_model=ItemOut,
             summary="Указать, сколько я возьму")
def claim(db: DB, user: Actor, trip_id: UUID, item_id: UUID, data: Take):
    """Пример – {"quantity":2} заменит вашу предыдущую отметку на две единицы."""
    return items.claim(db, user, trip_id, item_id, data)


@router.delete("/trips/{trip_id}/items/{item_id}/claim", status_code=204,
             summary="Снять свою отметку")
def release(db: DB, user: Actor, trip_id: UUID, item_id: UUID):
    """Пример – укажите id вещи, которую больше не берёте."""
    return items.release(db, user, trip_id, item_id)
