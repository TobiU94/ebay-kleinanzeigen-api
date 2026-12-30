"""
Offline tests for the sort and offer_type parameters, from the endpoints to the
requested Kleinanzeigen URLs.

Run with:
  pytest tests/test_sort_and_offer_param.py -v
"""

import asyncio
from datetime import datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from search_endpoints import (
    CategoryDirectoryStub,
    fake_request,
    on_every_search_endpoint,
    stub_search,
)

import routers.inserate_detailed_ultra as detailed_router
from scrapers.inserate_ultra_optimized import (
    UltraOptimizedScraper,
    ultra_optimized_scrape_inserate,
)
from utils.performance import PageMetrics


def _documented_parameter(client: TestClient, path: str, name: str) -> dict[str, Any]:
    parameters = client.get("/openapi.json").json()["paths"][path]["get"]["parameters"]
    [parameter] = [p for p in parameters if p["name"] == name]
    return parameter


def _assert_rejected(response: Any, name: str, allowed_values: list[str]) -> None:
    assert response.status_code == 422
    [error] = response.json()["detail"]
    assert error["loc"] == ["query", name]
    for value in allowed_values:
        assert f"'{value}'" in error["msg"]


@on_every_search_endpoint
@pytest.mark.parametrize("sort", ["newest", "recommended"])
def test_sort_reaches_the_scraper(client, monkeypatch, path, router, sort):
    calls = stub_search(monkeypatch, router)

    response = client.get(path, params={"sort": sort})

    assert response.status_code == 200
    assert [call["sort"] for call in calls] == [sort]


@on_every_search_endpoint
def test_sort_is_optional(client, monkeypatch, path, router):
    calls = stub_search(monkeypatch, router)

    response = client.get(path, params={"query": "Gaming PC"})

    assert response.status_code == 200
    assert [call["sort"] for call in calls] == [None]


@on_every_search_endpoint
def test_api_docs_describe_sort(client, path, router):
    sort = _documented_parameter(client, path, "sort")

    assert sort["required"] is False
    assert sort["schema"]["anyOf"][0]["enum"] == ["recommended", "newest"]
    assert "Top listings" in sort["description"]


@on_every_search_endpoint
@pytest.mark.parametrize("value", ["cheapest", "Newest", ""])
def test_unsupported_sort_is_rejected(client, monkeypatch, path, router, value):
    calls = stub_search(monkeypatch, router)

    response = client.get(path, params={"sort": value})

    _assert_rejected(response, "sort", ["recommended", "newest"])
    assert calls == []


@on_every_search_endpoint
@pytest.mark.parametrize(
    ("params", "sort", "offer_type"),
    [
        pytest.param({}, None, None, id="neither"),
        pytest.param({"offer_type": "offers"}, None, "offers", id="offers"),
        pytest.param({"offer_type": "wanted"}, None, "wanted", id="wanted"),
        pytest.param({"sort": "newest"}, "newest", None, id="sort"),
        pytest.param(
            {"sort": "newest", "offer_type": "offers"}, "newest", "offers", id="both"
        ),
    ],
)
def test_offer_type_and_sort_are_independent(
    client, monkeypatch, path, router, params, sort, offer_type
):
    calls = stub_search(monkeypatch, router)

    response = client.get(path, params=params)

    assert response.status_code == 200
    assert [(call["sort"], call["offer_type"]) for call in calls] == [
        (sort, offer_type)
    ]


@on_every_search_endpoint
def test_api_docs_describe_offer_type(client, path, router):
    offer_type = _documented_parameter(client, path, "offer_type")

    assert offer_type["required"] is False
    assert offer_type["schema"]["anyOf"][0]["enum"] == ["offers", "wanted"]
    assert "wanted ads" in offer_type["description"]


@on_every_search_endpoint
@pytest.mark.parametrize("value", ["all", "Offers", ""])
def test_unsupported_offer_type_is_rejected(client, monkeypatch, path, router, value):
    calls = stub_search(monkeypatch, router)

    response = client.get(path, params={"offer_type": value})

    _assert_rejected(response, "offer_type", ["offers", "wanted"])
    assert calls == []


@on_every_search_endpoint
def test_unknown_category_still_gives_a_warning(client, monkeypatch, path, router):
    calls = stub_search(monkeypatch, router)
    options = {"sort": "newest", "offer_type": "offers"}

    response = client.get(path, params={"category_id": 99999, **options})

    [call] = calls
    assert {name: call[name] for name in options} == options
    [warning] = response.json()["warnings"]
    assert "99999" in warning


@on_every_search_endpoint
def test_options_do_not_change_the_response_fields(client, monkeypatch, path, router):
    calls = stub_search(monkeypatch, router)
    search = {"category_id": 228}
    options = {"sort": "newest", "offer_type": "offers"}

    without_options = client.get(path, params=search).json()
    with_options = client.get(path, params=search | options).json()

    assert calls[1]["offer_type"] == "offers"
    assert with_options.keys() == without_options.keys()


@pytest.mark.parametrize(
    ("options", "expected_parameters"),
    [
        pytest.param({"sort": "newest"}, "sortingField=SORTING_DATE", id="sort"),
        pytest.param(
            {"sort": "newest", "offer_type": "offers"},
            "sortingField=SORTING_DATE&adType=OFFER",
            id="both",
        ),
    ],
)
async def test_options_and_filters_apply_to_every_page(
    stub_browser_manager, requested_urls, options, expected_parameters
):
    await ultra_optimized_scrape_inserate(
        stub_browser_manager,
        query="Gaming PC",
        location="Weilburg",
        radius=200,
        min_price=100,
        max_price=600,
        page=2,
        page_count=3,
        category_id=228,
        **options,
    )

    query_string = (
        f"keywords=Gaming+PC&locationStr=Weilburg&radius=200&{expected_parameters}"
    )
    assert requested_urls == [
        f"https://www.kleinanzeigen.de/s-preis:100:600/s-seite:{page}/c228?{query_string}"
        for page in (2, 3, 4)
    ]


def _listing(adid: str, day: int, is_top_ad: bool = False) -> dict[str, Any]:
    published_at = datetime(2026, 12, day).isoformat()
    return {"adid": adid, "published_at": published_at, "is_top_ad": is_top_ad}


def _stub_pages(
    monkeypatch: pytest.MonkeyPatch, pages: dict[int, list[dict[str, Any]]]
) -> list[int]:
    """Serve the given listings per page and record the requested page numbers."""
    requested_pages: list[int] = []

    async def fetch_page_stub(
        self: UltraOptimizedScraper,
        url: str,
        page_num: int,
        retry_count: int = 2,
        extra_selectors: dict[str, str] | None = None,
    ) -> tuple[list[dict], PageMetrics, dict[str, str]]:
        requested_pages.append(page_num)
        metrics = PageMetrics(
            page_number=page_num,
            url=url,
            start_time=0.0,
            end_time=0.1,
            success=True,
            retry_count=0,
            results_count=len(pages[page_num]),
        )
        return pages[page_num], metrics, {}

    monkeypatch.setattr(
        UltraOptimizedScraper, "ultra_optimized_fetch_page", fetch_page_stub
    )
    return requested_pages


OLD_TOP_LISTING = _listing("top", 1, is_top_ad=True)
PAGES_WITH_OLD_TOP_LISTING = {
    1: [OLD_TOP_LISTING, _listing("a", 30), _listing("b", 29)],
    2: [_listing("b", 29), _listing("c", 28)],
}


async def test_newest_keeps_the_order_of_the_pages(monkeypatch, stub_browser_manager):
    _stub_pages(monkeypatch, PAGES_WITH_OLD_TOP_LISTING)

    response = await ultra_optimized_scrape_inserate(
        stub_browser_manager, page_count=2, sort="newest"
    )

    assert [r["adid"] for r in response["results"]] == ["top", "a", "b", "c"]
    assert [r["is_top_ad"] for r in response["results"]] == [True, False, False, False]


async def test_min_publish_date_removes_old_top_listings_but_goes_on(
    monkeypatch, stub_browser_manager
):
    requested_pages = _stub_pages(monkeypatch, PAGES_WITH_OLD_TOP_LISTING)

    response = await ultra_optimized_scrape_inserate(
        stub_browser_manager,
        page_count=2,
        min_publish_date=datetime(2026, 12, 28),
        sort="newest",
    )

    assert requested_pages == [1, 2]
    assert [r["adid"] for r in response["results"]] == ["a", "b", "c"]


async def test_min_publish_date_stops_after_a_first_page_with_older_listings(
    monkeypatch, stub_browser_manager
):
    requested_pages = _stub_pages(
        monkeypatch,
        {1: [_listing("a", 30), _listing("b", 27)], 2: [_listing("c", 26)]},
    )

    response = await ultra_optimized_scrape_inserate(
        stub_browser_manager,
        page_count=2,
        min_publish_date=datetime(2026, 12, 28),
        sort="newest",
    )

    assert requested_pages == [1]
    assert [r["adid"] for r in response["results"]] == ["a"]


async def test_details_keep_the_order_of_the_search(monkeypatch):
    # The first listing gets its details last, and those of "c" fail.
    delays = {"a": 0.09, "b": 0.06, "c": 0.03, "d": 0.0}

    async def search_stub(**kwargs: Any) -> dict[str, Any]:
        return {"success": True, "results": [{"adid": adid} for adid in delays]}

    async def details_stub(
        browser_manager: object, listing_id: str, **kwargs: Any
    ) -> dict[str, Any]:
        await asyncio.sleep(delays[listing_id])
        return {"success": listing_id != "c", "data": {}, "time_taken": 0.0}

    monkeypatch.setattr(detailed_router, "ultra_optimized_scrape_inserate", search_stub)
    monkeypatch.setattr(detailed_router, "get_inserate_details_optimized", details_stub)

    # Called directly: test_response_schema.py covers the full response shape.
    body = await detailed_router.get_inserate_with_details(
        fake_request(CategoryDirectoryStub()),
        page=1,
        page_count=1,
        max_concurrent_details=5,
    )

    assert [listing["adid"] for listing in body["data"]] == ["a", "b", "d"]
