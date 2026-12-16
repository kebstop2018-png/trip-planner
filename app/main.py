from fastapi import FastAPI
from sqlalchemy import text

from app.db.session import engine

from app.api.routers import auth, users
from app.api.routers import items
from app.api.routers import dates
from app.api.routers import invites
from app.api.routers import trips, members
from app.core.errors import install
from app.core.middleware import Protection
from app.core.ratelimit import limiter

app = FastAPI(title="Совместные поездки", version="1.0")
app.add_middleware(Protection)
app.state.limiter = limiter
install(app)
app.include_router(items.router, prefix="/api/v1")
app.include_router(dates.router, prefix="/api/v1")
app.include_router(invites.router, prefix="/api/v1")
app.include_router(trips.router, prefix="/api/v1")
app.include_router(members.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")


@app.get("/health", summary="Проверить сервис и подключение к базе")
def health():
    """Пример ответа при доступной базе — {"status": "ok"}."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok"}
