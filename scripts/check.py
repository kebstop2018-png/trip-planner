"""Реальные HTTP-запросы к локальному сервису."""
import json
import secrets
import re
from threading import Barrier, Lock
from datetime import UTC, datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

count = 0
covered = set()
lock = Lock()


def documentation():
    with urlopen("http://127.0.0.1:8000/docs", timeout=10) as response:
        assert b"SwaggerUIBundle" in response.read()
    with urlopen("http://127.0.0.1:8000/openapi.json", timeout=10) as response:
        schema = json.load(response)
    assert schema["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"
    routes = set()
    for path, methods in schema["paths"].items():
        if path.startswith("/api/v1/"):
            for method, info in methods.items():
                assert info["summary"] and info["description"]
                routes.add((method.upper(), re.sub(r"\{[^}]+\}", "{}", path[7:])))
    assert len(routes) == 33, f"В Swagger найдено операций: {len(routes)}"
    return routes


def call(method, path, expected=200, token=None, **data):
    global count
    url = "http://127.0.0.1:8000" + (path if path == "/health" else "/api/v1" + path)
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps(data).encode() if data else None
    for attempt in range(3):
        try:
            response = urlopen(Request(url, body, headers, method=method), timeout=15)
        except HTTPError as exc:
            response = exc
        with response:
            raw = response.read()
            status = response.status
        if status == 429 and attempt < 2:
            print("Достигнут лимит входа. Жду 61 секунду.", flush=True)
            time.sleep(61)
            continue
        if status != expected and not (isinstance(expected, tuple) and status in expected):
            raise SystemExit(f"Ошибка {method} {path}: ожидался {expected}, получен {status}")
        result = json.loads(raw) if raw else None
        if status == 204:
            assert not raw
        if status >= 400:
            assert result["error"]["code"] and result["error"]["message"]
        with lock:
            count += 1
            if status < 300 and path != "/health":
                route = re.sub(r"/[0-9a-f-]{36}(?=/|$)", "/{}", path.split("?")[0])
                covered.add((method, route))
        return result


def main():
    if not __debug__:
        raise SystemExit("Запустите проверку без параметра -O")
    routes = documentation()
    assert call("GET", "/health") == {"status": "ok"}

    scenarios(call)
    assert routes == covered, f"Расхождение со Swagger: {routes ^ covered}"
    print(f"Проверено операций API: {len(covered)}/33. Запросов с проверкой ответа: {count}. Ошибок нет.")


def scenarios(call):
    """Одинаковые проверки для сетевого клиента и TestClient."""
    password = secrets.token_urlsafe()
    names = [role + secrets.token_hex(5) for role in ("owner", "guest", "other")]
    profiles, pairs = [], []
    for name in names:
        profile = call("POST", "/auth/register", 201, username=name.upper(),
                       email=name + "@EXAMPLE.ORG", display_name="Турист", password=password)
        assert profile["username"] == name and "password_hash" not in profile
        profiles.append(profile)
        pairs.append(call("POST", "/auth/login", username=name, password=password))
    a, b, c = [p["access_token"] for p in pairs]
    call("GET", "/users/me", 401)
    call("GET", "/users/me", 401, "bad")
    call("POST", "/auth/register", 409, username=names[0], email="x@example.org",
         display_name="Турист", password=password)
    bad = call("POST", "/auth/login", 401, username=names[0], password=password+"x")
    assert bad == call("POST", "/auth/login", 401, username="absent"+secrets.token_hex(5), password=password)
    call("PATCH", "/users/me", 422, a, role="owner")
    call("PATCH", "/users/me", 422, a, display_name="  ")
    call("PATCH", "/users/me", 413, a, display_name="x"*65537)
    call("PATCH", "/users/me", 409, a, email=profiles[1]["email"])
    assert call("PATCH", "/users/me", 200, a, display_name="Аня")["display_name"] == "Аня"
    old = pairs[2]["refresh_token"]
    new = call("POST", "/auth/refresh", refresh_token=old)
    call("POST", "/auth/refresh", 401, refresh_token=old)
    call("POST", "/auth/refresh", 401, refresh_token=new["refresh_token"])
    call("POST", "/auth/logout", 401, a, refresh_token=pairs[1]["refresh_token"])
    call("POST", "/auth/logout", 204, b, refresh_token=pairs[1]["refresh_token"])
    call("POST", "/auth/refresh", 401, refresh_token=pairs[1]["refresh_token"])
    assert call("GET", "/users/me", 200, b)["id"] == profiles[1]["id"]
    changed = secrets.token_urlsafe()
    call("PUT", "/users/me/password", 401, a, current_password=changed, new_password=password)
    call("PUT", "/users/me/password", 204, a, current_password=password, new_password=changed)
    call("GET", "/users/me", 401, a)
    call("POST", "/auth/refresh", 401, refresh_token=pairs[0]["refresh_token"])
    a = call("POST", "/auth/login", username=names[0], password=changed)["access_token"]

    def trip():
        result = call("POST", "/trips", 201, a, title="Лето", destination="Алтай")
        assert result["status"] == "planning"
        return "/trips/" + result["id"]

    t = trip()
    other = trip()
    assert len(call("GET", "/trips?limit=1&offset=1", 200, a)) == 1
    assert not call("GET", "/trips", 200, c)
    call("GET", "/trips?limit=101", 422, a)
    call("POST", "/trips", 422, a, title="\x00", destination="Омск")
    call("GET", t, 404, c)
    call("GET", t, 200, a)
    assert call("GET", t+"/members", 200, a)[0]["role"] == "owner"
    call("GET", t+"/members", 404, b)
    call("POST", t+"/leave", 409, a)
    call("DELETE", t+"/members/"+profiles[0]["id"], 409, a)
    call("DELETE", t+"/members/"+profiles[1]["id"], 404, a)
    call("PATCH", t, 422, a, status="confirmed")
    call("PATCH", t, 404, c, title="Новое")
    assert call("PATCH", t, 200, a, title="Поход")["title"] == "Поход"
    temp = trip()
    call("DELETE", temp, 404, c)
    call("PATCH", temp, 200, a, status="cancelled")
    call("PATCH", temp, 409, a, title="Поздно")
    call("DELETE", temp, 204, a)
    call("GET", temp, 404, a)

    def invite(path=t, index=1):
        row = call("POST", path+"/invites", 201, a, username=names[index].upper())
        assert row["status"] == "pending"
        return "/invites/"+row["id"]

    def join(path=t):
        assert call("POST", invite(path)+"/accept", 200, b)["status"] == "accepted"

    call("POST", t+"/invites", 409, a, username=names[0])
    call("POST", t+"/invites", 404, a, username="missing"+secrets.token_hex(5))
    i = invite()
    call("POST", t+"/invites", 409, a, username=names[1])
    assert call("GET", "/invites", 200, b)[0]["id"] == i.split("/")[-1]
    call("POST", i+"/accept", 404, c)
    call("DELETE", other+i, 404, a)
    call("DELETE", t+i, 204, a)
    call("DELETE", t+i, 409, a)
    call("POST", i+"/accept", 409, b)
    assert call("POST", invite()+"/decline", 200, b)["status"] == "declined"
    join()
    call("POST", t+"/invites", 409, a, username=names[1])
    call("GET", t+"/invites", 403, b)
    call("PATCH", t, 403, b, title="Новое")
    call("DELETE", t, 403, b)
    call("POST", t+"/invites", 403, b, username=names[2])
    call("DELETE", t+"/members/"+profiles[1]["id"], 204, a)
    call("GET", t, 404, b)
    join()
    call("POST", t+"/leave", 204, b)
    call("GET", t, 404, b)
    join()
    assert len(call("GET", t+"/members", 200, b)) == 2
    temp = trip()
    join(temp)
    pending = invite(temp, 2)
    call("PATCH", temp, 200, a, status="cancelled")
    assert call("GET", temp+"/invites", 200, a)[0]["status"] == "cancelled"
    call("POST", pending+"/accept", 409, c)
    call("POST", temp+"/leave", 204, b)
    call("DELETE", temp, 204, a)

    today = datetime.now(UTC).date()

    def dates(start, end):
        return dict(start_date=str(today+timedelta(days=start)), end_date=str(today+timedelta(days=end)))

    for interval in [(-1, 0), (5, 4), (1, 367)]:
        call("POST", t+"/dates", 422, a, **dates(*interval))
    d1 = "/dates/"+call("POST", t+"/dates", 201, a, **dates(1, 4))["id"]
    d2 = "/dates/"+call("POST", t+"/dates", 201, b, **dates(5, 5))["id"]
    call("POST", t+"/dates", 409, b, **dates(1, 4))
    call("GET", t+"/dates", 404, c)
    call("PUT", other+d1+"/vote", 404, a)
    call("DELETE", t+d1, 403, b)
    for _ in range(2):
        assert len(call("PUT", t+d1+"/vote", 200, b)["votes"]) == 1
    call("PUT", t+d2+"/vote", 200, b)
    assert all(row["votes"] for row in call("GET", t+"/dates", 200, a))
    for _ in range(2):
        call("DELETE", t+d1+"/vote", 204, b)
    call("POST", t+d1+"/select", 403, b)
    assert call("POST", t+d1+"/select", 200, a)["status"] == "confirmed"
    call("DELETE", t+d1, 409, a)
    assert call("POST", t+d2+"/select", 200, a)["start_date"] == dates(5, 5)["start_date"]
    call("DELETE", t+d1, 204, a)
    call("POST", t+"/leave", 204, b)
    remaining = call("GET", t+"/dates", 200, a)
    assert len(remaining) == 1 and not remaining[0]["votes"]
    join()

    items = t+"/items"
    call("POST", items, 422, a, name="Вода", quantity=0)
    call("POST", items, 422, a, name="Вода", quantity=1001)
    call("GET", items, 404, c)
    water = "/items/"+call("POST", items, 201, a, name="Вода", quantity=5)["id"]
    call("PATCH", t+water, 403, b, name="Сок")
    call("DELETE", t+water, 403, b)
    call("PUT", other+water+"/claim", 404, a, quantity=1)
    take = t+water+"/claim"
    assert call("PUT", take, 200, b, quantity=3)["remaining"] == 2
    assert call("PUT", take, 200, b, quantity=4)["remaining"] == 1
    call("PUT", take, 409, a, quantity=2)
    call("PATCH", t+water, 409, a, quantity=3)
    assert call("PATCH", t+water, 200, a, quantity=6)["remaining"] == 2
    for _ in range(2):
        call("DELETE", take, 204, b)
    tent = items+"/"+call("POST", items, 201, b, name="Палатка", quantity=1)["id"]

    start = Barrier(2, timeout=10)

    def race(token):
        start.wait()
        result = call("PUT", tent+"/claim", (200, 409), token, quantity=1)
        return "error" in result

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(race, [a, b])) == [False, True]
    row = call("GET", items+"?offset=1", 200, b)[0]
    assert len(row["claims"]) == 1 and row["remaining"] == 0
    call("PUT", take, 200, b, quantity=5)
    call("PUT", t+d2+"/vote", 200, b)
    call("DELETE", t+"/members/"+profiles[1]["id"], 204, a)
    assert not call("GET", t+"/dates", 200, a)[0]["votes"]
    rows = call("GET", items, 200, a)
    assert len(rows) == 2 and rows[0]["remaining"] == 6
    call("DELETE", tent, 204, a)
    call("PATCH", t, 200, a, status="cancelled")
    call("PUT", take, 409, a, quantity=1)
    call("POST", t+d2+"/select", 409, a)
    assert call("GET", items, 200, a)[0]["name"] == "Вода"
    call("DELETE", t, 204, a)
    call("DELETE", other, 204, a)


if __name__ == "__main__":
    main()
