from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def valid(cls, value):
        if value is None or isinstance(value, str) and (
            "\x00" in value or value.isspace() or not value.isprintable() and
            any(0xD800 <= ord(c) <= 0xDFFF for c in value)
        ):
            raise ValueError("Недопустимое значение")
        return value


class Patch(Input):
    @model_validator(mode="after")
    def nonempty(self):
        if not self.model_fields_set:
            raise ValueError("Укажите хотя бы одно поле")
        return self


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


Name = Annotated[str, Field(min_length=1, max_length=100)]
Username = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_]{3,32}$", examples=["anna_01"])]
Display = Annotated[str, Field(min_length=1, max_length=64, examples=["Анна"])]
Password = Annotated[str, Field(min_length=8, max_length=128)]
