"""
Offline tests for GET /categories.

Run with:
  pytest tests/test_categories_endpoint.py -v
"""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from playwright.async_api import Error as PlaywrightError
from starlette.datastructures import State

import main
from main import app
from utils.asyncio_optimizations import EventLoopOptimizer
from utils.category_directory import CategoryDirectory, CategoryList
from utils.category_list import Category, CategoryListUnavailable

READ_AT = datetime(2026, 12, 27, 20, 30, tzinfo=UTC)
CATEGORIES = [
    Category(161, "Elektronik", None, "Elektronik"),
    Category(228, "PCs", 161, "Elektronik > PCs"),
]


class DirectoryStub:
    """Answers with a fixed list, or fails if there is none."""

    def __init__(self, reason: str | None = None) -> None:
        self.reason = reason

    async def get(self) -> CategoryList:
        if self.reason:
            raise CategoryListUnavailable(self.reason)
        return CategoryList(read_at=READ_AT, categories=CATEGORIES)


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """The real app with stand-ins for the browser manager and the directory."""
    monkeypatch.setattr(app, "state", State())
    app.state.browser_manager = object()
    app.state.category_directory = DirectoryStub()
    return TestClient(app)


def test_all_categories_are_returned(client):
    response = client.get("/categories")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "read_at": "2026-12-27T20:30:00Z",
        "categories": [
            {
                "id": 161,
                "name": "Elektronik",
                "parent_id": None,
                "path": "Elektronik",
            },
            {
                "id": 228,
                "name": "PCs",
                "parent_id": 161,
                "path": "Elektronik > PCs",
            },
        ],
    }


def test_unavailable_list_is_an_error_with_the_reason(client):
    reason = "Kleinanzeigen answered with HTTP 403"
    app.state.category_directory = DirectoryStub(reason)

    response = client.get("/categories")

    assert response.status_code == 503
    assert response.json() == {"detail": f"Category list unavailable: {reason}"}


def test_old_list_is_returned_with_its_date_when_a_later_read_fails(client):
    times = iter([READ_AT] + [READ_AT + timedelta(hours=25)] * 10)
    answers = iter([CATEGORIES])

    async def read() -> list[Category]:
        for categories in answers:
            return categories
        raise CategoryListUnavailable("HTTP 403")

    app.state.category_directory = CategoryDirectory(read, lambda: next(times))
    client.get("/categories")

    response = client.get("/categories")

    assert response.status_code == 200
    assert response.json()["read_at"] == "2026-12-27T20:30:00Z"


def test_failed_read_is_not_repeated_by_the_next_request(client):
    reads = []

    async def read() -> list[Category]:
        reads.append(1)
        raise CategoryListUnavailable("HTTP 403")

    app.state.category_directory = CategoryDirectory(read, lambda: READ_AT)

    responses = [client.get("/categories") for _ in range(2)]

    assert [r.status_code for r in responses] == [503, 503]
    assert responses[0].json() == responses[1].json()
    assert len(reads) == 1


def test_refresh_returns_a_new_list_or_the_reason_of_the_failure(client):
    times = iter(READ_AT + timedelta(minutes=minute) for minute in range(100))
    failures: list[str] = []

    async def read() -> list[Category]:
        if failures:
            raise CategoryListUnavailable(failures[0])
        return CATEGORIES

    app.state.category_directory = CategoryDirectory(read, lambda: next(times))
    first = client.get("/categories").json()

    refreshed = client.get("/categories", params={"refresh": True}).json()
    assert refreshed["read_at"] > first["read_at"]

    failures.append("HTTP 403")
    failed = client.get("/categories", params={"refresh": True})
    assert failed.status_code == 503
    assert failed.json() == {"detail": "Category list unavailable: HTTP 403"}
    assert client.get("/categories").json() == refreshed


def test_browser_not_running(client):
    app.state.browser_manager = None

    assert client.get("/categories").status_code == 503


def test_root_lists_the_endpoint(client):
    assert "/categories" in client.get("/").json()["endpoints"]


def test_api_docs_show_the_error_and_only_the_refresh_parameter(client):
    operation = client.get("/openapi.json").json()["paths"]["/categories"]["get"]

    # Without other parameters it can't suggest or filter categories (FR-009).
    [parameter] = operation["parameters"]
    assert parameter["name"] == "refresh"
    assert parameter["required"] is False
    assert "503" in operation["responses"]


class BrowserManagerStub:
    """Starts no browser; counts the contexts it is asked for."""

    context_requests = 0

    def __init__(self, **limits: int) -> None:
        pass

    async def start(self) -> None:
        pass

    async def close(self) -> None:
        pass

    async def get_context(self) -> None:
        type(self).context_requests += 1
        raise PlaywrightError("no browser in this test")


def test_startup_creates_the_directory_without_reading(monkeypatch):
    # Everything the startup changes is shared with other tests; monkeypatch
    # restores it.
    monkeypatch.setattr(app, "state", State())
    monkeypatch.setattr(main, "browser_manager", None)
    monkeypatch.setattr(main, "OptimizedPlaywrightManager", BrowserManagerStub)
    monkeypatch.setattr(BrowserManagerStub, "context_requests", 0)
    monkeypatch.setattr(EventLoopOptimizer, "setup_uvloop", lambda: False)
    monkeypatch.setattr(EventLoopOptimizer, "optimize_event_loop", lambda: None)

    with TestClient(app) as client:
        assert isinstance(app.state.category_directory, CategoryDirectory)
        assert BrowserManagerStub.context_requests == 0

        response = client.get("/categories")

    assert "no browser in this test" in response.json()["detail"]
    assert BrowserManagerStub.context_requests == 1
