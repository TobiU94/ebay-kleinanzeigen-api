"""
Offline tests for reading Kleinanzeigen's category overview.

The extraction runs on a trimmed copy of the real page in a local Chromium page
(no network).

Run with:
  pytest tests/test_category_overview.py -v
"""

import asyncio
from pathlib import Path

import pytest
from playwright.async_api import async_playwright

from scrapers.category_overview import extract_overview
from utils.category_list import (
    Category,
    OverviewEntry,
    OverviewGroup,
    build_categories,
)

FIXTURE = Path(__file__).parent / "fixtures" / "category_overview.html"


async def _extract(html: str) -> list[OverviewGroup]:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            page = await browser.new_page()
            await page.route("**/*", lambda route: route.abort())
            await page.set_content(html)
            return await extract_overview(page)
        finally:
            await browser.close()


@pytest.fixture(scope="module")
def categories() -> list[Category]:
    html = FIXTURE.read_text(encoding="utf-8")
    return build_categories(asyncio.run(_extract(html)))


def test_every_category_of_the_tree_is_read_once(categories):
    # The hidden menu links the 15 top-level categories a second time.
    assert len(categories) == 164
    assert len([c for c in categories if c.parent_id is None]) == 15


def test_subcategory_has_its_parent(categories):
    assert Category(228, "PCs", 161, "Elektronik > PCs") in categories


def test_special_characters_are_kept(categories):
    assert "Künstler/-in & Musiker/-in" in [c.name for c in categories]


def test_entry_without_a_link_is_not_skipped():
    groups = asyncio.run(
        _extract(
            """<ul class="treelist">
              <li><h2><a href="/s-a/c1">A</a></h2><ul><li>B</li></ul></li>
              <li><ul><li><a href="/s-c/c3">C</a></li></ul></li>
            </ul>"""
        )
    )

    missing = OverviewEntry(None, None)
    assert groups == [
        OverviewGroup(OverviewEntry("/s-a/c1", "A"), [missing]),
        OverviewGroup(missing, [OverviewEntry("/s-c/c3", "C")]),
    ]
