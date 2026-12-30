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
UNKNOWN_CATEGORY = 99999

PC_SEARCH = {
    "query": "Gaming PC",
    "category_id": PCS,
    "location": "Weilburg",
    "radius": 200,
    "max_price": 600,
}
BOTH_OPTIONS = {"sort": "newest", "offer_type": "offers"}
# The PC search on the website, limited to offers and to wanted ads
WEBSITE_OFFERS, WEBSITE_WANTED_ADS = (
    f"https://www.kleinanzeigen.de/s-pcs/weilburg/anzeige:{offer_type}"
    "/preis::600/gaming-pc/k0c228l14447r200"
    for offer_type in ("angebote", "gesuche")
)
MAX_WANTED_ADS_TRIED = 5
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


@pytest.fixture(scope="module")
def get_from_website(live_request) -> Callable[[str], dict[str, Any]]:
    """Read a search from its website URL, which the API passes on unchanged."""

    def _get_from_website(url: str) -> dict[str, Any]:
        return live_request("POST", "/inserate-by-url", json={"url": url})

    return _get_from_website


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


def test_offers_have_the_total_of_the_website(get, get_from_website):
    def check() -> None:
        offers = get("/inserate", **PC_SEARCH, offer_type="offers")
        website = get_from_website(WEBSITE_OFFERS)
        everything = get("/inserate", **PC_SEARCH)

        assert offers["total_results"] == website["total_results"]
        assert offers["total_results"] < everything["total_results"]

    _repeat_once(check)


def test_wanted_ads_have_the_total_of_the_website(get, get_from_website):
    def check() -> None:
        wanted_ads = get("/inserate", **PC_SEARCH, offer_type="wanted")
        website = get_from_website(WEBSITE_WANTED_ADS)
        offers = get("/inserate", **PC_SEARCH, offer_type="offers")

        assert wanted_ads["results"]
        assert wanted_ads["total_results"] == website["total_results"]
        assert wanted_ads["total_results"] < offers["total_results"]

    _repeat_once(check)


def test_offers_leave_out_a_wanted_ad(get, get_from_website):
    # Listings without a photo have no title in the response (research.md, R7).
    wanted_ads = [
        listing
        for listing in get_from_website(WEBSITE_WANTED_ADS)["results"]
        if listing["title"]
    ]

    def finds(wanted_ad: dict[str, Any], **options: str) -> bool:
        response = get(
            "/inserate", query=wanted_ad["title"], category_id=PCS, **options
        )
        return wanted_ad["adid"] in {r["adid"] for r in response["results"]}

    for wanted_ad in wanted_ads[:MAX_WANTED_ADS_TRIED]:
        if finds(wanted_ad):
            assert not finds(wanted_ad, offer_type="offers")
            return
    pytest.fail("no search by title found its wanted ad, so nothing was checked")


def test_unknown_category_with_both_options_gives_a_warning(get):
    search = PC_SEARCH | {"category_id": UNKNOWN_CATEGORY}

    response = get("/inserate", **search, **BOTH_OPTIONS)

    assert response["results"]
    assert [w for w in response["warnings"] if str(UNKNOWN_CATEGORY) in w]


def test_detailed_search_applies_both_options(get):
    def check() -> None:
        detailed = get("/inserate-detailed", **PC_SEARCH, **BOTH_OPTIONS)
        everything = get("/inserate", **PC_SEARCH)

        _assert_newest_first(detailed["data"])
        assert detailed["total_results"] < everything["total_results"]

    _repeat_once(check)
