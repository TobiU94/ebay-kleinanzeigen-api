"""
Offline tests for the page number in URLs passed to POST /inserate-by-url.

The expected URLs are the website's own links to page 2, read on 2026-12-28
(see .specify/bugs/by-url-missing-pages/assessment.md).
"""

import pytest

from scrapers.inserate_by_url import inject_page

BASE = "https://www.kleinanzeigen.de"

PAGE_TWO_LINKS = [
    pytest.param(
        "/s-pcs/gaming-pc/k0c228",
        "/s-pcs/seite:2/gaming-pc/k0c228",
        id="category and term",
    ),
    pytest.param(
        "/s-pcs/preis:100:600/gaming-pc/k0c228",
        "/s-pcs/preis:100:600/seite:2/gaming-pc/k0c228",
        id="category, price and term",
    ),
    pytest.param(
        "/s-pcs/weilburg/gaming-pc/k0c228l14447r200",
        "/s-pcs/weilburg/seite:2/gaming-pc/k0c228l14447r200",
        id="category, location and term",
    ),
    pytest.param(
        "/s-autos/volkswagen/klima/k0c216+autos.marke_s:volkswagen",
        "/s-autos/volkswagen/seite:2/klima/k0c216+autos.marke_s:volkswagen",
        id="category, brand and term",
    ),
    pytest.param(
        "/s-weilburg/gaming-pc/k0l14447r200",
        "/s-weilburg/seite:2/gaming-pc/k0l14447r200",
        id="location and term",
    ),
    pytest.param(
        "/s-weilburg/preis::600/gaming-pc/k0l14447r200",
        "/s-weilburg/preis::600/seite:2/gaming-pc/k0l14447r200",
        id="location, price and term",
    ),
    pytest.param(
        "/s-weilburg/l14447r200",
        "/s-weilburg/seite:2/l14447r200",
        id="location only",
    ),
    pytest.param("/s-gaming-pc/k0", "/s-seite:2/gaming-pc/k0", id="term only"),
    pytest.param(
        "/s-preis:100:600/gaming-pc/k0",
        "/s-preis:100:600/seite:2/gaming-pc/k0",
        id="price and term",
    ),
    pytest.param(
        "/s-anzeige:angebote/gaming-pc/k0",
        "/s-anzeige:angebote/seite:2/gaming-pc/k0",
        id="ad type and term",
    ),
    pytest.param(
        "/s-autos/anzeige:angebote/preis::15000/c216",
        "/s-autos/anzeige:angebote/preis::15000/seite:2/c216",
        id="category without term",
    ),
]


@pytest.mark.parametrize(("search", "page_two"), PAGE_TWO_LINKS)
def test_page_two_matches_the_website(search: str, page_two: str) -> None:
    assert inject_page(BASE + search, 2) == BASE + page_two


@pytest.mark.parametrize(("search", "page_two"), PAGE_TWO_LINKS)
def test_page_one_of_a_page_two_url_is_the_original_search(
    search: str, page_two: str
) -> None:
    assert inject_page(BASE + page_two, 1) == BASE + search


@pytest.mark.parametrize(("search", "page_two"), PAGE_TWO_LINKS)
def test_existing_page_number_is_replaced(search: str, page_two: str) -> None:
    page_three = page_two.replace("seite:2", "seite:3")
    assert inject_page(BASE + page_two, 3) == BASE + page_three


@pytest.mark.parametrize(("search", "page_two"), PAGE_TWO_LINKS)
def test_page_one_leaves_the_url_unchanged(search: str, page_two: str) -> None:
    assert inject_page(BASE + search, 1) == BASE + search


@pytest.mark.parametrize(
    ("search", "page_two"),
    [
        ("/s-seite:1?keywords=Gaming+PC", "/s-seite:2?keywords=Gaming+PC"),
        (
            "/s-preis::600/s-seite:1?keywords=Gaming+PC",
            "/s-preis::600/seite:2?keywords=Gaming+PC",
        ),
        (
            "/s-preis::600/s-seite:1/c228?keywords=Gaming+PC",
            "/s-preis::600/seite:2/c228?keywords=Gaming+PC",
        ),
    ],
)
def test_term_in_the_query_string_is_kept(search: str, page_two: str) -> None:
    assert inject_page(BASE + search, 2) == BASE + page_two


def test_path_without_search_prefix_is_not_changed_on_page_one() -> None:
    assert inject_page(f"{BASE}/stadt/berlin", 1) == f"{BASE}/stadt/berlin"
