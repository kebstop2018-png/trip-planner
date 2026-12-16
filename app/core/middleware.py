from starlette.datastructures import MutableHeaders

from app.core.errors import error


class Protection:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        started = False

        async def secure(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = "no-referrer"
                headers["Cache-Control"] = "no-store"
            await send(message)

        body = bytearray()
        while True:
            part = await receive()
            if part["type"] == "http.disconnect":
                return
            if len(body) + len(part["body"]) > 65536:
                return await error(413, "too_large", "Тело больше 64 КБ")(scope, receive, secure)
            body.extend(part["body"])
            if not part.get("more_body"):
                break

        consumed = False

        async def replay():
            nonlocal consumed
            if consumed:
                return await receive()
            consumed = True
            return {"type": "http.request", "body": bytes(body)}

        try:
            await self.app(scope, replay, secure)
        except Exception:
            if started:
                raise
            await error(500, "internal", "Внутренняя ошибка")(scope, receive, secure)
