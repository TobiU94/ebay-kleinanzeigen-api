"""
Offline tests for the category_id parameter, from the endpoint to the
requested Kleinanzeigen URL.

Run with:
  pytest tests/test_category_param.py -v
"""

from scrapers.inserate_ultra_optimized import ultra_optimized_scrape_inserate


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
