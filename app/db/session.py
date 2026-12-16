from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

engine = create_engine(URL.create(
    "postgresql+psycopg", username="planner", host="db", database="trips",
    password=settings.postgres_password.get_secret_value(),
), hide_parameters=True, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)
