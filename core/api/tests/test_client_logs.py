"""Errors from the browser (PRD 16 §6): what is logged, what never is, who may send
them and how many. Unit tests: no database."""

import re
from collections.abc import AsyncIterator, Mapping, Sequence
from pathlib import Path

import pytest
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient
from structlog.testing import capture_logs

from core.api.auth.tests.support import USERS, settings
from core.api.client_logs import PER_MINUTE, ROUTE
from core.api.main import create_app

pytestmark = pytest.mark.anyio

URL = "/api/client-logs"
FRAME = "/_next/static/chunks/0_5q2bcwx3saq.js:1:2345"
REPORT = {
    "kind": "TypeError",
    "where": "settings/profile",
    "route": "/settings/profile/",
    "frames": [FRAME],
}


@pytest.fixture
async def http(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[AsyncClient]:
    monkeypatch.setenv("IQ_PLUGINS_ENABLED", "[]")
    app = create_app(settings(ui_auth_users_json=USERS))
    async with LifespanManager(app) as manager:
        transport = ASGITransport(app=manager.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client


async def sign_in(http: AsyncClient, user: str) -> dict[str, str]:
    reply = await http.post(
        "/api/auth/login", json={"username": user, "password": USERS[user]["password"]}
    )
    http.cookies.clear()
    return {"Authorization": f"Bearer {reply.json()['token']}"}


def reports(logs: Sequence[Mapping[str, object]]) -> list[Mapping[str, object]]:
    return [line for line in logs if line["event"] == "ui.client_error"]


@pytest.mark.parametrize("user", ["val", "eli", "ada"])
async def test_any_signed_in_role_can_report_an_error(
    http: AsyncClient, user: str
) -> None:
    who = await sign_in(http, user)
    with capture_logs() as logs:
        reply = await http.post(URL, json=REPORT, headers=who)
    assert (reply.status_code, reply.content) == (204, b"")
    [line] = reports(logs)
    assert line == {
        "event": "ui.client_error",
        "log_level": "error",
        "outcome": "error",
        "error": {"kind": "TypeError", "frames": [FRAME]},
        "attrs": {"where": "settings/profile", "route": "/settings/profile/"},
    }  # and nothing else: not who, not the message


async def test_signed_out_is_refused_and_logs_nothing(http: AsyncClient) -> None:
    with capture_logs() as logs:
        assert (await http.post(URL, json=REPORT)).status_code == 401
    assert reports(logs) == []


@pytest.mark.parametrize(
    "change",
    [
        {"message": "Maria Lopez isn't a number"},
        {"stack": "Error: Maria Lopez"},
        {"kind": "Maria Lopez"},
        {"where": "Maria Lopez"},
        {"frames": ["Maria Lopez"]},
        {"frames": ["https://evil.example/_next/a.js:1:2"]},
        {"frames": [f"{FRAME}\nMaria Lopez"]},
        {"frames": [FRAME] * 11},
        {"route": "/" + "a" * 200},
        {"kind": None},
    ],
)
async def test_anything_out_of_shape_is_refused_and_never_logged(
    http: AsyncClient, change: dict[str, object]
) -> None:
    who = await sign_in(http, "eli")
    with capture_logs() as logs:
        reply = await http.post(URL, json=REPORT | change, headers=who)
    assert reply.status_code == 422
    assert reports(logs) == []
    assert "Maria" not in str(logs)
    assert "Maria" not in reply.text


@pytest.mark.parametrize(
    ("route", "logged"),
    [
        ("/", "/"),
        ("/requests/contract/", "/requests/contract/"),
        ("/maria.lopez@example.com/", "<unmatched>"),
        ("/requests/CR-1042/", "<unmatched>"),
        ("/requests/?cr=CR-1042", "<unmatched>"),
    ],
)
async def test_only_a_page_of_ours_is_logged(
    http: AsyncClient, route: str, logged: str
) -> None:
    who = await sign_in(http, "eli")
    with capture_logs() as logs:
        await http.post(URL, json=REPORT | {"route": route}, headers=who)
    [line] = reports(logs)
    assert line["attrs"] == {"where": "settings/profile", "route": logged}


async def test_a_flood_from_one_person_stops_and_leaves_others_alone(
    http: AsyncClient,
) -> None:
    eli, val = await sign_in(http, "eli"), await sign_in(http, "val")
    with capture_logs() as logs:
        replies = [
            (await http.post(URL, json=REPORT, headers=eli)).status_code
            for _ in range(PER_MINUTE + 2)
        ]
        other = await http.post(URL, json=REPORT, headers=val)
    assert replies == [204] * PER_MINUTE + [429] * 2
    assert other.status_code == 204
    assert len(reports(logs)) == PER_MINUTE + 1


def test_every_page_of_the_site_is_one_the_log_knows() -> None:
    """A new page with a digit or a capital in its address would log as unmatched."""
    app = Path(__file__).parents[3] / "web" / "app"
    pages = [p.parent.relative_to(app).parts for p in app.rglob("page.tsx")]
    routes = [
        "/" + "".join(f"{part}/" for part in parts if not re.match(r"\(.*\)$", part))
        for parts in pages
    ]
    assert len(routes) >= 7
    assert [route for route in routes if not ROUTE.fullmatch(route)] == []
