"""
Offline tests for reading Kleinanzeigen's category overview.

The extraction runs on a trimmed copy of the real page in a local Chromium page
(no network).

Run with:
  pytest tests/test_category_overview.py -v
"""

import asyncio
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright

from scrapers import category_overview
from scrapers.category_overview import extract_overview, read_category_overview
from utils.category_list import (
    Category,
    CategoryListUnavailable,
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


def test_ids_and_paths_are_unique_although_names_repeat(categories):
    assert len({c.id for c in categories}) == len(categories)
    assert len({c.path for c in categories}) == len(categories)
    assert len({c.name for c in categories}) < len(categories)


def test_path_tells_categories_with_the_same_name_apart(categories):
    paths = {c.id: c.path for c in categories if c.name == "Elektronik"}
    assert paths == {161: "Elektronik", 293: "Dienstleistungen > Elektronik"}

    paths = {c.id: c.path for c in categories}
    assert paths[401] == "Nachbarschaftshilfe > Nachbarschaftshilfe"


def test_top_level_category_has_its_name_as_path(categories):
    top_level = [c for c in categories if c.parent_id is None]
    assert [c.path for c in top_level] == [c.name for c in top_level]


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


class BrowserStub:
    """Browser manager, context and page in one; `fail_at` names the failing step."""

    def __init__(self, status: int = 200, fail_at: str = "", hang_at: str = ""):
        self.status = status
        self.fail_at = fail_at
        self.hang_at = hang_at
        self.opened_urls: list[str] = []
        self.released: list[object] = []

    async def _step(self, name: str) -> None:
        if name == self.hang_at:
            await asyncio.Event().wait()
        if name == self.fail_at:
            raise PlaywrightError(f"{name} broke")

    async def get_context(self) -> BrowserStub:
        await self._step("get_context")
        return self

    async def release_context(self, context: object) -> None:
        self.released.append(context)
        await self._step("release_context")

    async def new_page(self) -> BrowserStub:
        await self._step("new_page")
        return self

    async def goto(self, url: str, **kwargs: Any) -> SimpleNamespace:
        self.opened_urls.append(url)
        await self._step("goto")
        return SimpleNamespace(status=self.status)

    async def evaluate(self, script: str, arg: Any) -> list[dict[str, Any]]:
        await self._step("evaluate")
        top = {"link": "/s-multimedia-elektronik/c161", "name": "Elektronik"}
        return [{"top": top, "subcategories": [{"link": "/s-pcs/c228", "name": "PCs"}]}]


@pytest.fixture
def short_time_limits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(category_overview, "READ_TIMEOUT_SECONDS", 0.05)
    monkeypatch.setattr(category_overview, "CLEANUP_TIMEOUT_SECONDS", 0.05)


async def test_overview_is_opened_once_and_the_context_given_back():
    browser = BrowserStub()

    categories = await read_category_overview(browser)

    assert [c.id for c in categories] == [161, 228]
    assert browser.opened_urls == ["https://www.kleinanzeigen.de/s-kategorien.html"]
    assert browser.released == [browser]


async def test_other_status_than_200_is_a_failed_read():
    browser = BrowserStub(status=403)

    with pytest.raises(CategoryListUnavailable, match="HTTP 403"):
        await read_category_overview(browser)

    assert browser.released == [browser]


@pytest.mark.parametrize("step", ["get_context", "new_page", "goto", "evaluate"])
async def test_browser_error_is_a_failed_read(step):
    browser = BrowserStub(fail_at=step)

    with pytest.raises(CategoryListUnavailable, match=f"{step} broke"):
        await read_category_overview(browser)

    assert browser.released == ([] if step == "get_context" else [browser])


@pytest.mark.parametrize("step", ["get_context", "goto"])
async def test_exceeded_time_limit_is_a_failed_read(short_time_limits, step):
    browser = BrowserStub(hang_at=step)

    with pytest.raises(CategoryListUnavailable, match="longer than 0.05 seconds"):
        await asyncio.wait_for(read_category_overview(browser), timeout=1)

    assert browser.released == ([] if step == "get_context" else [browser])


@pytest.mark.parametrize("problem", ["fail_at", "hang_at"])
async def test_broken_cleanup_is_logged_and_keeps_the_result(
    short_time_limits, caplog, problem
):
    browser = BrowserStub(**{problem: "release_context"})

    categories = await asyncio.wait_for(read_category_overview(browser), timeout=1)

    assert [c.id for c in categories] == [161, 228]
    [record] = [r for r in caplog.records if r.name == category_overview.__name__]
    assert record.levelname == "ERROR"
