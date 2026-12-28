"""
Offline tests for the category_id parameter, from the endpoint to the
requested Kleinanzeigen URL.

Run with:
  pytest tests/test_category_param.py -v
"""

import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

import routers.inserate_detailed_ultra as detailed_router
import routers.inserate_ultra as inserate_router
from main import app
from scrapers.inserate_ultra_optimized import ultra_optimized_scrape_inserate
from utils.category_directory import CategoryList
from utils.category_list import Category, CategoryListUnavailable

ENDPOINTS = [
    pytest.param("/inserate", inserate_router, id="inserate"),
    pytest.param("/inserate-detailed", detailed_router, id="inserate-detailed"),
]
on_every_search_endpoint = pytest.mark.parametrize(("path", "router"), ENDPOINTS)


UNKNOWN_CATEGORY_WARNING = (
    "Category ID 99999 is not in the current category list. Kleinanzeigen probably "
    "ignored it, so the results may come from all categories. See GET /categories "
    "for valid IDs."
)


class CategoryDirectoryStub:
    """Knows only category 228; counts how often it is asked."""

    def __init__(self) -> None:
        self.requests = 0
        self.available = True

    async def get(self) -> CategoryList:
        self.requests += 1
        if not self.available:
            raise CategoryListUnavailable("HTTP 403")
        return CategoryList(
            read_at=datetime(2026, 12, 27, tzinfo=UTC),
            categories=[Category(228, "PCs", 161, "Elektronik > PCs")],
        )


@pytest.fixture
def directory() -> CategoryDirectoryStub:
    return CategoryDirectoryStub()


@pytest.fixture
def client(
    monkeypatch: pytest.MonkeyPatch, directory: CategoryDirectoryStub
) -> TestClient:
    """The real app with a stand-in browser manager; scrapers are stubbed."""
    monkeypatch.setattr(app.state, "browser_manager", object(), raising=False)
    monkeypatch.setattr(app.state, "category_directory", directory, raising=False)
    return TestClient(app)


def _request(directory: object) -> SimpleNamespace:
    """A request for calling an endpoint directly, without HTTP."""
    state = SimpleNamespace(browser_manager=object(), category_directory=directory)
    return SimpleNamespace(app=SimpleNamespace(state=state))


def _stub_search(monkeypatch: pytest.MonkeyPatch, router) -> list[dict[str, Any]]:
    """Replace the router's search scraper and record the arguments of each call."""
    calls: list[dict[str, Any]] = []

    async def search_stub(**kwargs: Any) -> dict[str, Any]:
        calls.append(kwargs)
        return {
            "success": True,
            "results": [],
            "unique_results": 0,
            "time_taken": 0.1,
            "performance_metrics": {},
        }

    monkeypatch.setattr(router, "ultra_optimized_scrape_inserate", search_stub)
    return calls


@on_every_search_endpoint
@pytest.mark.parametrize("category_id", [228, 99999])
def test_category_reaches_the_scraper(client, monkeypatch, path, router, category_id):
    calls = _stub_search(monkeypatch, router)

    response = client.get(path, params={"category_id": category_id})

    assert response.status_code == 200
    assert [call["category_id"] for call in calls] == [category_id]


@on_every_search_endpoint
def test_category_is_optional(client, monkeypatch, path, router):
    calls = _stub_search(monkeypatch, router)

    response = client.get(path, params={"query": "Gaming PC"})

    assert response.status_code == 200
    assert [call["category_id"] for call in calls] == [None]


@on_every_search_endpoint
@pytest.mark.parametrize("value", ["abc", "0", "-5"])
def test_malformed_category_is_rejected(client, monkeypatch, path, router, value):
    calls = _stub_search(monkeypatch, router)

    response = client.get(path, params={"category_id": value})

    assert response.status_code == 422
    [error] = response.json()["detail"]
    assert error["loc"] == ["query", "category_id"]
    assert error["input"] == value
    assert calls == []


@on_every_search_endpoint
def test_api_docs_point_to_the_category_list_and_the_warning(client, path, router):
    parameters = client.get("/openapi.json").json()["paths"][path]["get"]["parameters"]

    [category] = [p for p in parameters if p["name"] == "category_id"]
    assert category["required"] is False
    assert "GET /categories" in category["description"]
    assert "warning" in category["description"]


@on_every_search_endpoint
def test_unexpected_search_error_is_logged(client, monkeypatch, caplog, path, router):
    async def failing_search(**kwargs: Any) -> dict[str, Any]:
        raise RuntimeError("search broke")

    monkeypatch.setattr(router, "ultra_optimized_scrape_inserate", failing_search)

    response = client.get(path)

    assert response.status_code == 500
    [record] = [r for r in caplog.records if r.name == router.__name__]
    assert record.levelname == "ERROR"
    assert "search broke" in str(record.exc_info[1])


async def test_failed_listing_details_are_logged(monkeypatch, caplog):
    async def search_stub(**kwargs: Any) -> dict[str, Any]:
        listings = [{"adid": "111"}, {"adid": "222"}]
        return {"success": True, "results": listings, "time_taken": 0.1}

    async def details_stub(
        browser_manager: object, listing_id: str, **kwargs: Any
    ) -> dict[str, Any]:
        if listing_id == "222":
            raise RuntimeError("details broke")
        return {"success": True, "data": {"id": listing_id}, "time_taken": 0.1}

    monkeypatch.setattr(detailed_router, "ultra_optimized_scrape_inserate", search_stub)
    monkeypatch.setattr(detailed_router, "get_inserate_details_optimized", details_stub)

    # Called directly: test_response_schema.py covers the full response shape.
    body = await detailed_router.get_inserate_with_details(
        _request(CategoryDirectoryStub()),
        page=1,
        page_count=1,
        max_concurrent_details=5,
        category_id=None,
    )

    assert [listing["adid"] for listing in body["data"]] == ["111"]
    assert body["performance_metrics"]["listings_found"] == 2
    assert body["performance_metrics"]["details_fetched"] == 1
    [record] = [r for r in caplog.records if r.name == detailed_router.__name__]
    assert "222" in record.getMessage()
    assert "details broke" in str(record.exc_info[1])


CARD = {
    "adid": "111",
    "url": "https://www.kleinanzeigen.de/s-anzeige/x/111-228-1",
    "title": "Gaming PC",
    "price": "500",
    "location": "Weilburg",
    "description": "",
    "is_top_ad": False,
}


def _stub_details(monkeypatch: pytest.MonkeyPatch) -> None:
    async def details_stub(
        browser_manager: object, listing_id: str, **kwargs: Any
    ) -> dict[str, Any]:
        return {"success": True, "data": {"id": listing_id}, "time_taken": 0.1}

    monkeypatch.setattr(detailed_router, "get_inserate_details_optimized", details_stub)


async def _search_directly(
    router, directory: object, category_id: int | None
) -> dict[str, Any]:
    """Call the search endpoint without HTTP, so its tasks stay observable."""
    if router is detailed_router:
        return await router.get_inserate_with_details(
            _request(directory),
            page=1,
            page_count=1,
            max_concurrent_details=5,
            category_id=category_id,
        )
    return await router.get_inserate_ultra_optimized(
        _request(directory), page=1, page_count=1, category_id=category_id
    )


def _search_result(listings: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    return {
        "success": True,
        "results": listings,
        "unique_results": len(listings),
        "time_taken": 0.0,
        "performance_metrics": {},
        **extra,
    }


@on_every_search_endpoint
@pytest.mark.parametrize("listings", [[], [CARD]], ids=["no listings", "listings"])
async def test_unknown_category_gives_a_warning_and_the_same_listings(
    monkeypatch, directory, path, router, listings
):
    async def search_stub(**kwargs: Any) -> dict[str, Any]:
        return _search_result(list(listings))

    monkeypatch.setattr(router, "ultra_optimized_scrape_inserate", search_stub)
    _stub_details(monkeypatch)

    without_category = await _search_directly(router, directory, None)
    unknown_category = await _search_directly(router, directory, 99999)

    listings_key = "data" if router is detailed_router else "results"
    assert len(unknown_category[listings_key]) == len(listings)
    assert unknown_category[listings_key] == without_category[listings_key]
    assert unknown_category["warnings"] == [UNKNOWN_CATEGORY_WARNING]
    assert "warnings" not in without_category


@on_every_search_endpoint
def test_warning_is_part_of_the_http_response(client, monkeypatch, path, router):
    _stub_search(monkeypatch, router)

    response = client.get(path, params={"category_id": 99999})

    assert response.json()["warnings"] == [UNKNOWN_CATEGORY_WARNING]


@on_every_search_endpoint
def test_known_category_gives_no_warning(client, monkeypatch, path, router):
    _stub_search(monkeypatch, router)

    response = client.get(path, params={"category_id": 228})

    assert response.status_code == 200
    assert "warnings" not in response.json()


@on_every_search_endpoint
def test_search_without_category_does_not_read_the_list(
    client, monkeypatch, directory, path, router
):
    _stub_search(monkeypatch, router)

    response = client.get(path)

    assert "warnings" not in response.json()
    assert directory.requests == 0


@on_every_search_endpoint
def test_search_works_without_a_category_list(
    client, monkeypatch, directory, path, router
):
    _stub_search(monkeypatch, router)
    directory.available = False

    response = client.get(path, params={"category_id": 99999})

    assert response.status_code == 200
    assert "warnings" not in response.json()
    assert directory.requests == 1


def test_warnings_of_the_scraper_follow_the_category_warning(client, monkeypatch):
    summary = {"total": 1}

    async def search_stub(**kwargs: Any) -> dict[str, Any]:
        return _search_result([], warnings=["Slow page"], warning_summary=summary)

    monkeypatch.setattr(inserate_router, "ultra_optimized_scrape_inserate", search_stub)

    body = client.get("/inserate", params={"category_id": 99999}).json()

    assert body["warnings"] == [UNKNOWN_CATEGORY_WARNING, "Slow page"]
    assert body["warning_summary"] == summary


class SlowDirectoryStub(CategoryDirectoryStub):
    """Answers only once `may_answer` is set."""

    def __init__(self) -> None:
        super().__init__()
        self.asked = asyncio.Event()
        self.may_answer = asyncio.Event()
        self.cancelled = asyncio.Event()

    async def get(self) -> CategoryList:
        self.asked.set()
        try:
            await self.may_answer.wait()
        except asyncio.CancelledError:
            self.cancelled.set()
            raise
        return await super().get()


@on_every_search_endpoint
async def test_search_and_check_run_at_the_same_time(monkeypatch, path, router):
    directory = SlowDirectoryStub()

    async def search_stub(**kwargs: Any) -> dict[str, Any]:
        await asyncio.wait_for(directory.asked.wait(), timeout=1)
        directory.may_answer.set()
        return _search_result([])

    monkeypatch.setattr(router, "ultra_optimized_scrape_inserate", search_stub)

    body = await _search_directly(router, directory, 99999)

    assert body["warnings"] == [UNKNOWN_CATEGORY_WARNING]


async def test_details_do_not_wait_for_the_check(monkeypatch):
    directory = SlowDirectoryStub()
    check_delay = 0.3

    async def search_stub(**kwargs: Any) -> dict[str, Any]:
        return _search_result([CARD])

    async def details_stub(*args: Any, **kwargs: Any) -> dict[str, Any]:
        # The check ends only after the details have been fetched.
        asyncio.get_running_loop().call_later(check_delay, directory.may_answer.set)
        return {"success": True, "data": {}, "time_taken": 0.0}

    monkeypatch.setattr(detailed_router, "ultra_optimized_scrape_inserate", search_stub)
    monkeypatch.setattr(detailed_router, "get_inserate_details_optimized", details_stub)

    body = await asyncio.wait_for(
        _search_directly(detailed_router, directory, 99999), timeout=2
    )

    assert body["warnings"] == [UNKNOWN_CATEGORY_WARNING]
    assert body["performance_metrics"]["detail_phase_time"] < check_delay / 2
    assert body["time_taken"] >= check_delay * 0.9


@on_every_search_endpoint
async def test_failed_search_answers_at_once_and_cancels_the_check(
    monkeypatch, caplog, path, router
):
    directory = SlowDirectoryStub()

    async def failing_search(**kwargs: Any) -> dict[str, Any]:
        await asyncio.wait_for(directory.asked.wait(), timeout=1)
        raise RuntimeError("search broke")

    monkeypatch.setattr(router, "ultra_optimized_scrape_inserate", failing_search)

    with pytest.raises(HTTPException) as error:
        await asyncio.wait_for(_search_directly(router, directory, 99999), timeout=2)

    assert error.value.status_code == 500
    assert error.value.detail == "Internal server error"
    [record] = [r for r in caplog.records if r.name == router.__name__]
    assert "search broke" in str(record.exc_info[1])
    await asyncio.wait_for(directory.cancelled.wait(), timeout=1)


async def test_category_and_filters_apply_to_every_page(
    stub_browser_manager, requested_urls
):
    filters = {
        "query": "Gaming PC",
        "location": "Weilburg",
        "radius": 200,
        "min_price": 100,
        "max_price": 600,
        "page": 2,
        "page_count": 3,
    }

    await ultra_optimized_scrape_inserate(
        stub_browser_manager, category_id=228, **filters
    )

    query_string = "keywords=Gaming+PC&locationStr=Weilburg&radius=200"
    assert requested_urls == [
        f"https://www.kleinanzeigen.de/s-preis:100:600/s-seite:{page}/c228?{query_string}"
        for page in (2, 3, 4)
    ]

    # SC-005: the category costs no extra page requests.
    requests_with_category = len(requested_urls)
    requested_urls.clear()
    await ultra_optimized_scrape_inserate(stub_browser_manager, **filters)
    assert len(requested_urls) == requests_with_category
