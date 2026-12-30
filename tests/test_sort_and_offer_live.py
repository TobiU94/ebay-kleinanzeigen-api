"""
Live integration tests for the sort and offer_type parameters
(specs/005-sort-and-offer-type/quickstart.md).

Requires the server to be running:
  uvicorn main:app

Run with:
  pytest tests/test_sort_and_offer_live.py -v -m integration

Kleinanzeigen silently ignores parameters it doesn't understand, so these tests
check that an option changes the result. New listings can appear between two
requests; a comparison that fails is therefore repeated once.
"""

from collections.abc import Callable
from typing import Any

import pytest

pytestmark = pytest.mark.integration

PCS = 228
CARS = 216

PC_SEARCH = {
    "query": "Gaming PC",
    "category_id": PCS,
    "location": "Weilburg",
    "radius": 200,
    "max_price": 600,
}
# The default order of cars is not by date, unlike that of many other searches
# (research.md, R2).
CAR_SEARCHES = [
    {"query": query, "category_id": CARS, "location": "Weilburg", "radius": 50}
    for query in ("golf", "passat", "polo")
]
# Kleinanzeigen shows up to two top listings at the start of a page. For cars,
# is_top_ad is missing on some of them (research.md, R6), so they are left out
# by their place.
TOP_LISTING_PLACES = 2


def _repeat_once(check: Callable[[], None]) -> None:
    try:
        check()
    except AssertionError:
        check()


def _without_top_listings(listings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Top listings come first whatever the order, and vary between requests."""
    return [listing for listing in listings if not listing["is_top_ad"]]


def _dates(listings: list[dict[str, Any]]) -> list[str]:
    return [
        listing["published_at"]
        for listing in _without_top_listings(listings)
        if listing["published_at"]
    ]


def _is_newest_first(listings: list[dict[str, Any]]) -> bool:
    dates = _dates(listings)
    return dates == sorted(dates, reverse=True)


def _assert_newest_first(listings: list[dict[str, Any]]) -> None:
    assert len(_dates(listings)) > 1, "expected several listings with a date"
    assert _is_newest_first(listings), _dates(listings)


def test_newest_first_continues_across_pages(get):
    def check() -> None:
        response = get("/inserate", **PC_SEARCH, sort="newest", page_count=2)

        assert response["pages_fetched"] == 2
        assert len(response["results"]) > 27, "expected listings from two pages"
        _assert_newest_first(response["results"])

    _repeat_once(check)


def test_newest_first_changes_the_order(get):
    def order_changes(search: dict[str, Any]) -> bool:
        default, newest = (
            get("/inserate", **search, **option)["results"][TOP_LISTING_PLACES:]
            for option in ({}, {"sort": "newest"})
        )
        _assert_newest_first(newest)
        # Compared by date: which listings are top listings varies.
        return not _is_newest_first(default)

    def check() -> None:
        assert any(order_changes(search) for search in CAR_SEARCHES)

    _repeat_once(check)
