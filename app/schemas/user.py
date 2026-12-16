from datetime import datetime
from uuid import UUID
from pydantic import EmailStr
from app.schemas.common import Display, Input, Output, Password, Patch


class Profile(Output):
    id: UUID
    username: str
    email: str
    display_name: str
    created_at: datetime


class Edit(Patch):
    display_name: Display | None = None
    email: EmailStr | None = None


class Change(Input):
    current_password: Password
    new_password: Password
