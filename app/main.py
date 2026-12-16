from fastapi import FastAPI
from sqlalchemy import text

from app.api.routers import auth, dates, invites, items, members, trips, users
from app.core.errors import install
from app.core.middleware import Protection
from app.core.ratelimit import limiter
from app.db.session import engine

app = FastAPI(title="Совместные поездки", version="1.0")
app.add_middleware(Protection)
app.state.limiter = limiter
install(app)
for module in (auth, users, trips, members, invites, dates, items):
    app.include_router(module.router, prefix="/api/v1")


@app.get("/health", summary="Проверить сервис и подключение к базе")
def health():
    """Пример ответа при доступной базе – {"status": "ok"}."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok"}
