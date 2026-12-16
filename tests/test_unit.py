import secrets
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core import security
from app.core.errors import Conflict, Forbidden, Unauthorized
from app.schemas.auth import Login
from app.schemas.date import Proposal
from app.schemas.item import Create
from app.schemas.trip import Edit
from app.services.access import active, author_or_owner
from app.services.invites import expired, pending


def test_password_hash():
    value = secrets.token_urlsafe()
    hashed = security.passwords.hash(value)
    assert hashed != value and security.passwords.hash(value) != hashed
    assert security.passwords.verify(value, hashed)
    assert not security.passwords.verify(value + "x", hashed)


def test_token_identity_and_version():
    user = SimpleNamespace(id=uuid4(), token_version=4)
    token = security.access(user)
    assert security.decode(token) == (user.id, 4)
    assert security.digest(token) != token
    with pytest.raises(Unauthorized):
        security.decode("invalid")


@pytest.mark.parametrize("size", [7, 129])
def test_password_length(size):
    with pytest.raises(ValidationError):
        Login(username="alice", password="x" * size)


@pytest.mark.parametrize("value", [0, 1001, True, "1", 1.5])
def test_quantity_must_be_bounded_integer(value):
    with pytest.raises(ValidationError):
        Create(name="Палатка", quantity=value)


@pytest.mark.parametrize("fields", [{}, {"title": None}, {"title": "  "},
                                    {"title": "a\x00"}, {"owner": True}])
def test_invalid_patch(fields):
    with pytest.raises(ValidationError):
        Edit(**fields)


@pytest.mark.parametrize("days", [-1, 0, 365, 366])
def test_trip_duration(days):
    start = datetime.now(UTC).date() + timedelta(days=1)
    data = dict(start_date=str(start), end_date=str(start + timedelta(days=days)))
    if 0 <= days <= 365:
        assert Proposal(**data).start_date == start
    else:
        with pytest.raises(ValidationError):
            Proposal(**data)


def test_date_format():
    with pytest.raises(ValidationError):
        Proposal(start_date="01.01.2030", end_date="2030-01-02")


def test_cancelled_trip_is_read_only():
    with pytest.raises(Conflict):
        active(SimpleNamespace(status="cancelled"))


@pytest.mark.parametrize("role,author", [("owner", False), ("participant", True),
                                         ("participant", False)])
def test_edit_rights(role, author):
    member = SimpleNamespace(role=role, user_id=1)
    row = SimpleNamespace(author_id=1 if author else 2)
    if role == "owner" or author:
        author_or_owner(member, row)
    else:
        with pytest.raises(Forbidden):
            author_or_owner(member, row)


def test_expired_invite():
    row = SimpleNamespace(status="pending", expires_at=datetime.now(UTC) - timedelta(seconds=1))
    assert expired(row)
    with pytest.raises(Conflict) as err:
        pending(row)
    assert err.value.code == "invite_expired"
    row.status = "accepted"
    assert not expired(row)
