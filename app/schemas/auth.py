from pydantic import EmailStr, Field
from app.schemas.common import Display, Input, Output, Password, Username


class Login(Input):
    username: Username
    password: Password


class Register(Login):
    email: EmailStr
    display_name: Display


class Refresh(Input):
    refresh_token: str = Field(min_length=1)


class Pair(Output):
    access_token: str
    refresh_token: str
