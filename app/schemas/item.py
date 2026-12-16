from datetime import datetime
from typing import Annotated
from uuid import UUID
from pydantic import Field

from app.schemas.common import Input, Name, Output, Patch

Quantity = Annotated[int, Field(ge=1, le=1000, strict=True)]


class Create(Input):
    name: Name = Field(examples=["Бутылки воды"])
    quantity: Quantity


class Edit(Patch):
    name: Name | None = None
    quantity: Quantity | None = None


class Take(Input):
    quantity: int = Field(ge=1, strict=True)


class ClaimOut(Output):
    user_id: UUID
    quantity: int


class ItemOut(Output):
    id: UUID
    trip_id: UUID
    author_id: UUID
    name: str
    quantity: int
    created_at: datetime
    claims: list[ClaimOut]
    remaining: int
