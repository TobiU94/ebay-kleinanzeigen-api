"""
Offline tests for the category_id parameter, from the endpoint to the
requested Kleinanzeigen URL.

Run with:
  pytest tests/test_category_param.py -v
"""

from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

import routers.inserate_detailed_ultra as detailed_router
import routers.inserate_ultra as inserate_router
from main import app
from scrapers.inserate_ultra_optimized import ultra_optimized_scrape_inserate

ENDPOINTS = [
    pytest.param("/inserate", inserate_router, id="inserate"),
    pytest.param("/inserate-detailed", detailed_router, id="inserate-detailed"),
]
on_every_search_endpoint = pytest.mark.parametrize(("path", "router"), ENDPOINTS)


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """The real app with a stand-in browser manager; scrapers are stubbed."""
    monkeypatch.setattr(app.state, "browser_manager", object(), raising=False)
    return TestClient(app)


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
def test_api_docs_explain_where_to_find_the_category_id(client, path, router):
    parameters = client.get("/openapi.json").json()["paths"][path]["get"]["parameters"]

    [category] = [p for p in parameters if p["name"] == "category_id"]
    assert category["required"] is False
    assert "k0c228l14447r200" in category["description"]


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
    state = SimpleNamespace(browser_manager=object())
    request = SimpleNamespace(app=SimpleNamespace(state=state))
    body = await detailed_router.get_inserate_with_details(
        request, page=1, page_count=1, max_concurrent_details=5
    )

    assert [listing["adid"] for listing in body["data"]] == ["111"]
    assert body["performance_metrics"]["listings_found"] == 2
    assert body["performance_metrics"]["details_fetched"] == 1
    [record] = [r for r in caplog.records if r.name == detailed_router.__name__]
    assert "222" in record.getMessage()
    assert "details broke" in str(record.exc_info[1])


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
