from fastapi import FastAPI
from sqlalchemy import text

from app.db.session import engine

app = FastAPI(title="Совместные поездки", version="1.0")


@app.get("/health", summary="Проверить сервис и подключение к базе")
def health():
    """Пример ответа при доступной базе — {"status": "ok"}."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok"}
