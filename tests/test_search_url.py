"""
Offline tests for the Kleinanzeigen search URLs.

Kleinanzeigen silently ignores URL parts it doesn't understand, so the expected
URLs are written out in full.

Run with:
  pytest tests/test_search_url.py -v
"""

import pytest

from scrapers.inserate_ultra_optimized import ultra_optimized_scrape_inserate

BASE = "https://www.kleinanzeigen.de"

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
