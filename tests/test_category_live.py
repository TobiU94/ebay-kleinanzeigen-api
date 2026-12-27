"""
Live integration tests for the category_id filter (specs/001-search-category-filter).

Requires the server to be running:
  uvicorn main:app

Run with:
  pytest tests/test_category_live.py -v -m integration

Kleinanzeigen silently ignores filters it doesn't understand, so these tests
compare result counts instead of only checking that results come back.
"""

import re
import time
from collections.abc import Callable
from typing import Any

import httpx
import pytest

pytestmark = pytest.mark.integration

BASE_URL = "http://localhost:8000"
COOLDOWN = 5  # seconds between requests to avoid rate limiting

PCS = 228
ELEKTRONIK = 161  # parent category of PCS
UNKNOWN_CATEGORY = 99999

GAMING_PC_NEAR_WEILBURG = {
    "query": "Gaming PC",
    "location": "Weilburg",
    "radius": 200,
}

Search = Callable[..., dict[str, Any]]


@pytest.fixture(scope="module")
def search() -> Search:
    """Search through the API; equal requests are sent only once."""
    responses: dict[tuple, dict[str, Any]] = {}
    with httpx.Client(base_url=BASE_URL, timeout=300) as client:
        try:
            client.get("/", timeout=5).raise_for_status()
        except httpx.HTTPError:
            pytest.skip("Server not running — start with: uvicorn main:app")

        def _search(path: str = "/inserate", **filters: Any) -> dict[str, Any]:
            key = (path, *sorted(filters.items()))
            if key not in responses:
                if responses:
                    time.sleep(COOLDOWN)
                response = client.get(path, params=GAMING_PC_NEAR_WEILBURG | filters)
                response.raise_for_status()
                responses[key] = response.json()
            return responses[key]

        yield _search


def _category_ids(listings: list[dict[str, Any]]) -> set[int]:
    """Listing URLs end in <ad id>-<category id>-<location id>."""
    return {int(listing["url"].rsplit("-", 2)[1]) for listing in listings}


def _prices(listings: list[dict[str, Any]]) -> list[int]:
    """Prices of all listings that show one."""
    matches = (re.match(r"\d+", listing["price"]) for listing in listings)
    return [int(match[0]) for match in matches if match]


def test_only_listings_from_the_category(search):
    response = search(category_id=PCS)

    assert response["results"]
    assert _category_ids(response["results"]) == {PCS}


def test_category_combines_with_price_on_every_page(search):
    response = search(category_id=PCS, max_price=600, page_count=2)

    assert response["pages_fetched"] == 2
    assert len(response["results"]) > 27, "expected listings from two pages"
    assert _category_ids(response["results"]) == {PCS}
    assert max(_prices(response["results"])) <= 600
    assert response["total_results"] < search(category_id=PCS)["total_results"]


def test_parent_category_includes_its_subcategories(search):
    in_pcs = search(category_id=PCS)["total_results"]
    in_elektronik = search(category_id=ELEKTRONIK)["total_results"]
    in_all_categories = search()["total_results"]

    assert in_pcs < in_elektronik < in_all_categories


def test_unknown_category_returns_the_search_without_category(search):
    response = search(category_id=UNKNOWN_CATEGORY)

    assert len(_category_ids(response["results"])) > 1
    # New listings can appear between the two requests.
    assert response["total_results"] == pytest.approx(
        search()["total_results"], rel=0.01
    )


def test_detailed_search_applies_the_category(search):
    response = search("/inserate-detailed", category_id=PCS)

    assert response["data"]
    assert _category_ids(response["data"]) == {PCS}
    assert response["total_results"] == pytest.approx(
        search(category_id=PCS)["total_results"], rel=0.01
    )
