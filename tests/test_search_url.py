"""
Offline tests for the Kleinanzeigen search URLs.

Kleinanzeigen silently ignores URL parts it doesn't understand, so the expected
URLs are written out in full.

Run with:
  pytest tests/test_search_url.py -v
"""

import pytest

from scrapers.inserate_ultra_optimized import ultra_optimized_scrape_inserate
from utils.search_url import build_search_url

BASE = "https://www.kleinanzeigen.de"

NO_FILTERS = {
    "query": None,
    "location": None,
    "radius": None,
    "min_price": None,
    "max_price": None,
    "page": 1,
}

# (filters, URL of page 1) for searches without a category
URLS_WITHOUT_CATEGORY = [
    pytest.param({}, f"{BASE}/s-seite:1", id="nothing set"),
    pytest.param(
        {"query": "Gaming PC"},
        f"{BASE}/s-seite:1?keywords=Gaming+PC",
        id="query only",
    ),
    pytest.param(
        {"query": "Tür & Schloß"},
        f"{BASE}/s-seite:1?keywords=T%C3%BCr+%26+Schlo%C3%9F",
        id="umlauts and special characters",
    ),
    pytest.param(
        {"min_price": 100}, f"{BASE}/s-preis:100:/s-seite:1", id="min price only"
    ),
    pytest.param(
        {"max_price": 600}, f"{BASE}/s-preis::600/s-seite:1", id="max price only"
    ),
    pytest.param(
        {
            "query": "Gaming PC",
            "location": "Weilburg",
            "radius": 200,
            "min_price": 100,
            "max_price": 600,
        },
        f"{BASE}/s-preis:100:600/s-seite:1"
        "?keywords=Gaming+PC&locationStr=Weilburg&radius=200",
        id="all filters",
    ),
]


@pytest.mark.parametrize(("filters", "expected_url"), URLS_WITHOUT_CATEGORY)
async def test_scraper_requests_url_without_category(
    stub_browser_manager, requested_urls, filters, expected_url
):
    await ultra_optimized_scrape_inserate(stub_browser_manager, **filters)

    assert requested_urls == [expected_url]


async def test_scraper_requests_every_page(stub_browser_manager, requested_urls):
    await ultra_optimized_scrape_inserate(
        stub_browser_manager, query="Gaming PC", max_price=600, page=2, page_count=3
    )

    assert requested_urls == [
        f"{BASE}/s-preis::600/s-seite:2?keywords=Gaming+PC",
        f"{BASE}/s-preis::600/s-seite:3?keywords=Gaming+PC",
        f"{BASE}/s-preis::600/s-seite:4?keywords=Gaming+PC",
    ]


@pytest.mark.parametrize(("filters", "expected_url"), URLS_WITHOUT_CATEGORY)
def test_build_search_url_without_category(filters, expected_url):
    assert build_search_url(**(NO_FILTERS | filters)) == expected_url


def test_build_search_url_uses_given_page():
    assert build_search_url(**(NO_FILTERS | {"page": 3})) == f"{BASE}/s-seite:3"


@pytest.mark.parametrize(
    ("filters", "expected_url"),
    [
        pytest.param(
            {"query": "Gaming PC", "category_id": 228},
            f"{BASE}/s-seite:1/c228?keywords=Gaming+PC",
            id="query and category",
        ),
        pytest.param(
            {"category_id": 228}, f"{BASE}/s-seite:1/c228", id="category only"
        ),
        pytest.param(
            {"query": "Gaming PC", "category_id": 99999},
            f"{BASE}/s-seite:1/c99999?keywords=Gaming+PC",
            id="unknown category is left to Kleinanzeigen",
        ),
    ],
)
def test_build_search_url_with_category(filters, expected_url):
    assert build_search_url(**(NO_FILTERS | filters)) == expected_url


@pytest.mark.parametrize(
    ("filters", "expected_url"),
    [
        pytest.param(
            {
                "query": "Gaming PC",
                "location": "Weilburg",
                "radius": 200,
                "max_price": 600,
                "page": 2,
            },
            f"{BASE}/s-preis::600/s-seite:2/c228"
            "?keywords=Gaming+PC&locationStr=Weilburg&radius=200",
            id="example from the contract",
        ),
        pytest.param(
            {"min_price": 100}, f"{BASE}/s-preis:100:/s-seite:1/c228", id="min price"
        ),
        pytest.param(
            {"location": "Weilburg", "radius": 200},
            f"{BASE}/s-seite:1/c228?locationStr=Weilburg&radius=200",
            id="location without query",
        ),
    ],
)
def test_build_search_url_combines_category_with_other_filters(filters, expected_url):
    url = build_search_url(**(NO_FILTERS | filters | {"category_id": 228}))

    assert url == expected_url


ALL_OTHER_FILTERS = {
    "query": "Gaming PC",
    "location": "Weilburg",
    "radius": 200,
    "min_price": 100,
    "max_price": 600,
    "page": 2,
    "category_id": 228,
}
URL_WITH_ALL_OTHER_FILTERS = (
    f"{BASE}/s-preis:100:600/s-seite:2/c228"
    "?keywords=Gaming+PC&locationStr=Weilburg&radius=200"
)


@pytest.mark.parametrize(
    ("filters", "expected_url"),
    [
        pytest.param({}, f"{BASE}/s-seite:1?sortingField=SORTING_DATE", id="alone"),
        pytest.param(
            ALL_OTHER_FILTERS,
            f"{URL_WITH_ALL_OTHER_FILTERS}&sortingField=SORTING_DATE",
            id="all other filters",
        ),
    ],
)
def test_build_search_url_sorts_by_newest(filters, expected_url):
    url = build_search_url(**(NO_FILTERS | filters | {"sort": "newest"}))

    assert url == expected_url


@pytest.mark.parametrize("sort", ["recommended", None])
def test_build_search_url_leaves_out_the_default_order(sort):
    url = build_search_url(**(NO_FILTERS | ALL_OTHER_FILTERS | {"sort": sort}))

    assert url == URL_WITH_ALL_OTHER_FILTERS


@pytest.mark.parametrize(
    ("filters", "expected_url"),
    [
        pytest.param({}, f"{BASE}/s-seite:1?adType=OFFER", id="alone"),
        pytest.param(
            ALL_OTHER_FILTERS | {"sort": "newest"},
            f"{URL_WITH_ALL_OTHER_FILTERS}&sortingField=SORTING_DATE&adType=OFFER",
            id="all other filters",
        ),
        pytest.param(
            {
                "query": "Gaming PC",
                "location": "Weilburg",
                "radius": 200,
                "category_id": 228,
                "sort": "newest",
            },
            f"{BASE}/s-seite:1/c228?keywords=Gaming+PC&locationStr=Weilburg"
            "&radius=200&sortingField=SORTING_DATE&adType=OFFER",
            id="without a maximum price",
        ),
    ],
)
def test_build_search_url_limits_to_offers(filters, expected_url):
    url = build_search_url(**(NO_FILTERS | filters | {"offer_type": "offers"}))

    assert url == expected_url


def test_build_search_url_limits_to_wanted_ads():
    url = build_search_url(
        **(NO_FILTERS | ALL_OTHER_FILTERS | {"offer_type": "wanted"})
    )

    assert url == f"{URL_WITH_ALL_OTHER_FILTERS}&adType=WANTED"


def test_build_search_url_without_offer_type():
    url = build_search_url(**(NO_FILTERS | ALL_OTHER_FILTERS | {"offer_type": None}))

    assert url == URL_WITH_ALL_OTHER_FILTERS
