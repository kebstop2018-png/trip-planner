from datetime import date, datetime
from typing import Literal
from uuid import UUID
from pydantic import ConfigDict, Field

from app.schemas.common import Input, Name, Output, Patch


class Create(Input):
    title: Name = Field(examples=["На выходные"])
    destination: Name = Field(examples=["Алтай"])
    description: str = Field(default="", max_length=1000)


class Edit(Patch):
    model_config = ConfigDict(json_schema_extra={"examples": [{"title": "Выходные на Алтае"}]})
    title: Name | None = None
    destination: Name | None = None
    description: str | None = Field(default=None, max_length=1000)
    status: Literal["cancelled"] | None = None


class TripOut(Output):
    id: UUID
    title: str
    destination: str
    description: str
    status: str
    start_date: date | None
    end_date: date | None
    created_at: datetime
    updated_at: datetime
