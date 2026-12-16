from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException


class DomainError(Exception):
    def __init__(self, message, code=None):
        self.message = message
        self.code = code


class NotFound(DomainError):
    def __init__(self):
        super().__init__("Объект не найден")


class Unauthorized(DomainError):
    def __init__(self, message="Требуется повторный вход"):
        super().__init__(message)


class Forbidden(DomainError):
    def __init__(self):
        super().__init__("Недостаточно прав")


class Conflict(DomainError):
    pass


def error(status, code, message):
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


def install(app):
    codes = {NotFound: (404, "not_found"), Forbidden: (403, "forbidden"),
             Unauthorized: (401, "unauthorized"), Conflict: (409, "conflict")}

    @app.exception_handler(DomainError)
    async def domain(request: Request, exc):
        status, code = codes[type(exc)]
        return error(status, exc.code or code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        field = ".".join(map(str, exc.errors()[0]["loc"]))
        return error(422, "invalid_data", f"Проверьте данные в поле {field[:100]}")

    @app.exception_handler(HTTPException)
    async def http(request, exc):
        return error(exc.status_code, "http_error", "Адрес или метод недоступен")

    @app.exception_handler(RateLimitExceeded)
    async def limit(request, exc):
        return error(429, "rate_limit", "Слишком много попыток. Подождите минуту")

    @app.exception_handler(IntegrityError)
    async def duplicate(request, exc):
        if getattr(exc.orig, "sqlstate", None) == "23505":
            return error(409, "duplicate", "Такая запись уже существует")
        return error(500, "internal", "Внутренняя ошибка")
