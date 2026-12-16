import re
import secrets
from datetime import UTC, datetime, timedelta
from threading import Lock
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import digest
from app.db.session import SessionLocal
from app.main import app
from app.models.date import Option
from app.models.invite import Invite
from app.models.item import Claim
from app.models.token import RefreshToken
from scripts.check import scenarios


@pytest.fixture
def client():
    with TestClient(app) as http:
        yield http


def request(client, method, path, expected=200, token=None, **data):
    headers = {"Authorization": "Bearer " + token} if token else {}
    response = client.request(method, "/api/v1" + path, headers=headers, json=data or None)
    codes = expected if isinstance(expected, tuple) else (expected,)
    assert response.status_code in codes, (method, path, response.status_code)
    assert response.headers["cache-control"] == "no-store"
    if response.status_code == 204:
        assert not response.content
    elif response.status_code >= 400:
        error = response.json()["error"]
        assert error["code"] and error["message"]
    return response


def test_all_operations(client):
    """Сравниваем фактические успешные вызовы с полным списком OpenAPI."""
    paths = client.get("/openapi.json").json()["paths"]
    routes = {(method.upper(), re.sub(r"\{[^}]+\}", "{}", path)) for path, methods in paths.items()
              if path.startswith("/api/v1/") for method in methods}
    assert len(routes) == 33
    successes, failures = set(), set()
    lock = Lock()

    def call(method, path, expected=200, token=None, **data):
        response = request(client, method, path, expected, token, **data)
        with lock:
            if response.is_success:
                route = re.sub(r"/[0-9a-f-]{36}(?=/|$)", "/{}", response.request.url.path)
                successes.add((method, route))
            else:
                failures.add(response.status_code)
        return response.json() if response.content else None

    scenarios(call)
    assert successes == routes
    assert {401, 403, 404, 409, 422} <= failures


def account(client):
    name = "test" + secrets.token_hex(6)
    fields = dict(username=name, password=secrets.token_urlsafe())
    request(client, "POST", "/auth/register", 201, email=name + "@example.org",
            display_name="Турист", **fields)
    return name, request(client, "POST", "/auth/login", **fields).json()


def test_expired_refresh(client):
    _, pair = account(client)
    token = pair["refresh_token"]
    with SessionLocal.begin() as db:
        row = db.scalars(select(RefreshToken).filter_by(token_hash=digest(token))).one()
        row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    request(client, "POST", "/auth/refresh", 401, refresh_token=token)


def test_invite_expiry_and_reissue(client):
    _, owner = account(client)
    name, guest = account(client)
    a, b = owner["access_token"], guest["access_token"]
    trip = request(client, "POST", "/trips", 201, a, title="Поход", destination="Алтай").json()
    path = "/trips/" + trip["id"] + "/invites"
    invite = request(client, "POST", path, 201, a, username=name).json()
    ident = invite["id"]
    with SessionLocal.begin() as db:
        row = db.get(Invite, UUID(ident))
        assert abs(row.expires_at - row.created_at - timedelta(days=7)) < timedelta(seconds=5)
        row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    assert request(client, "GET", "/invites", 200, b).json()[0]["status"] == "expired"
    assert request(client, "GET", path, 200, a).json()[0]["status"] == "expired"
    for action in ("accept", "decline"):
        response = request(client, "POST", f"/invites/{ident}/{action}", 409, b)
        assert response.json()["error"]["code"] == "invite_expired"
    new = request(client, "POST", path, 201, a, username=name).json()
    assert new["id"] != ident
    request(client, "POST", "/invites/" + new["id"] + "/accept", 200, b)


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_missing_trip(client):
    _, owner = account(client)
    request(client, "DELETE", "/trips/" + str(uuid4()), 404, owner["access_token"])


def test_unknown_route(client):
    assert client.get("/missing").json()["error"]["code"] == "http_error"


def protected_routes():
    public = {"/auth/register", "/auth/login", "/auth/refresh"}
    routes = []
    for path, methods in app.openapi()["paths"].items():
        if not path.startswith("/api/v1/"):
            continue
        path = path.removeprefix("/api/v1")
        if path not in public:
            routes.extend((method.upper(), path) for method in methods)
    assert len(routes) == 30
    return routes


@pytest.mark.parametrize("method,path", protected_routes())
def test_login_required(client, method, path):
    concrete = re.sub(r"\{[^}]+\}", lambda match: str(uuid4()), path)
    response = request(client, method, concrete, 401)
    assert response.json()["error"]["code"] == "unauthorized"


def test_reused_refresh_revokes_replacement(client):
    _, pair = account(client)
    old = pair["refresh_token"]
    new = request(client, "POST", "/auth/refresh", refresh_token=old).json()["refresh_token"]
    assert old != new
    request(client, "POST", "/auth/refresh", 401, refresh_token=old)
    request(client, "POST", "/auth/refresh", 401, refresh_token=new)


def test_unknown_refresh(client):
    request(client, "POST", "/auth/refresh", 401, refresh_token=secrets.token_urlsafe())


@pytest.mark.parametrize("path", ["/auth/register", "/auth/login", "/auth/refresh"])
def test_missing_fields(client, path):
    request(client, "POST", path, 422)


def test_cancelled_trip_keeps_history(client):
    _, pair = account(client)
    token = pair["access_token"]
    trip = request(client, "POST", "/trips", 201, token, title="Июль", destination="Омск").json()
    path = "/trips/" + trip["id"]
    request(client, "PATCH", path, 200, token, status="cancelled")
    request(client, "POST", path + "/items", 409, token, name="Рюкзак", quantity=1)
    assert request(client, "GET", path, 200, token).json()["status"] == "cancelled"
    assert request(client, "GET", path + "/items", 200, token).json() == []


def test_select_date_rechecks_start(client):
    _, pair = account(client)
    token = pair["access_token"]
    trip = request(client, "POST", "/trips", 201, token, title="Июль", destination="Омск").json()
    path = "/trips/" + trip["id"]
    today = datetime.now(UTC).date()
    option = request(client, "POST", path + "/dates", 201, token,
                     start_date=str(today), end_date=str(today + timedelta(days=2))).json()
    select_path = path + "/dates/" + option["id"] + "/select"
    with SessionLocal.begin() as db:
        db.get(Option, UUID(option["id"])).start_date = today - timedelta(days=1)
    request(client, "POST", select_path, 409, token)
    saved = request(client, "GET", path, 200, token).json()
    assert saved["status"] == "planning"
    assert saved["start_date"] is None and saved["end_date"] is None
    with SessionLocal.begin() as db:
        db.get(Option, UUID(option["id"])).start_date = today
    assert request(client, "POST", select_path, 200, token).json()["start_date"] == str(today)


def test_item_removal_clears_claims(client):
    _, pair = account(client)
    name, guest = account(client)
    a, b = pair["access_token"], guest["access_token"]
    trip = request(client, "POST", "/trips", 201, a, title="Поход", destination="Алтай").json()
    path = "/trips/" + trip["id"]
    invite = request(client, "POST", path + "/invites", 201, a, username=name).json()
    request(client, "POST", "/invites/" + invite["id"] + "/accept", 200, b)
    item = request(client, "POST", path + "/items", 201, a, name="Палатка", quantity=1).json()
    url = path + "/items/" + item["id"]
    assert request(client, "PUT", url + "/claim", 200, b, quantity=1).json()["remaining"] == 0
    request(client, "DELETE", url, 204, a)
    assert request(client, "GET", path + "/items", 200, b).json() == []
    with SessionLocal() as db:
        assert db.scalar(select(Claim).filter_by(item_id=UUID(item["id"]))) is None
