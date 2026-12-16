from datetime import date, datetime, UTC
from uuid import UUID

from pydantic import ConfigDict, model_validator, field_validator

from app.schemas.common import Input, Output


class Proposal(Input):
    model_config = ConfigDict(json_schema_extra={"examples": [
        {"start_date": "2030-06-10", "end_date": "2030-06-12"}
    ]})
    start_date: date
    end_date: date

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def date_string(cls, value):
        if not isinstance(value, str) or len(value) != 10 or value[4] != "-" or value[7] != "-":
            raise ValueError("Укажите дату ГГГГ-ММ-ДД")
        return value

    @model_validator(mode="after")
    def range_allowed(self):
        if self.start_date < datetime.now(UTC).date() or not 0 <= (self.end_date - self.start_date).days <= 365:
            raise ValueError("Проверьте начало и продолжительность поездки")
        return self


class VoteOut(Output):
    user_id: UUID
    created_at: datetime


class DateOut(Output):
    id: UUID
    trip_id: UUID
    author_id: UUID
    start_date: date
    end_date: date
    created_at: datetime
    votes: list[VoteOut]
