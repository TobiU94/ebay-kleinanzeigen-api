"""Reads all categories from Kleinanzeigen's category overview."""

import asyncio
import logging

from playwright.async_api import BrowserContext, Page
from playwright.async_api import Error as PlaywrightError

from utils.browser import OptimizedPlaywrightManager
from utils.category_list import (
    Category,
    CategoryListUnavailable,
    OverviewEntry,
    OverviewGroup,
    build_categories,
)
from utils.search_url import KLEINANZEIGEN_BASE_URL

logger = logging.getLogger(__name__)

OVERVIEW_URL = f"{KLEINANZEIGEN_BASE_URL}/s-kategorien.html"
READ_TIMEOUT_SECONDS = 10  # includes waiting for a free browser context
CLEANUP_TIMEOUT_SECONDS = 5
HTTP_OK = 200

# Only the category tree: a hidden menu on the page repeats the top-level
# categories.
TREE_GROUP_SELECTOR = "ul.treelist > li"
TOP_LINK_SELECTOR = ":scope > h2 a"
SUBCATEGORY_SELECTOR = ":scope > ul > li"

_READ_TREE_SCRIPT = """
([groupSelector, topLinkSelector, subcategorySelector]) => {
    const toEntry = (link) => ({
        link: link?.getAttribute("href") ?? null,
        name: link?.textContent.trim() ?? null,
    });
    return [...document.querySelectorAll(groupSelector)].map((group) => ({
        top: toEntry(group.querySelector(topLinkSelector)),
        subcategories: [...group.querySelectorAll(subcategorySelector)].map(
            (item) => toEntry(item.querySelector("a"))
        ),
    }));
}
"""


async def extract_overview(page: Page) -> list[OverviewGroup]:
    """Return the entries of the category tree on a loaded overview page."""
    groups = await page.evaluate(
        _READ_TREE_SCRIPT,
        [TREE_GROUP_SELECTOR, TOP_LINK_SELECTOR, SUBCATEGORY_SELECTOR],
    )
    return [
        OverviewGroup(
            top=OverviewEntry(**group["top"]),
            subcategories=[OverviewEntry(**entry) for entry in group["subcategories"]],
        )
        for group in groups
    ]


async def read_category_overview(
    browser_manager: OptimizedPlaywrightManager,
) -> list[Category]:
    """Load the overview from Kleinanzeigen and return its categories.

    Makes one attempt. Raises CategoryListUnavailable with the reason if the
    page can't be read or the list on it is incomplete.
    """
    context = None
    try:
        async with asyncio.timeout(READ_TIMEOUT_SECONDS):
            context = await browser_manager.get_context()
            groups = await _load_overview(context)
    except TimeoutError as exc:
        raise CategoryListUnavailable(
            f"reading the overview took longer than {READ_TIMEOUT_SECONDS} seconds"
        ) from exc
    except PlaywrightError as exc:
        raise CategoryListUnavailable(f"browser error: {exc.message}") from exc
    finally:
        if context is not None:
            await _give_back(browser_manager, context)
    return build_categories(groups)


async def _load_overview(context: BrowserContext) -> list[OverviewGroup]:
    page = await context.new_page()
    response = await page.goto(OVERVIEW_URL, wait_until="domcontentloaded")
    if response is None:
        raise CategoryListUnavailable("Kleinanzeigen sent no response")
    if response.status != HTTP_OK:
        raise CategoryListUnavailable(
            f"Kleinanzeigen answered with HTTP {response.status}"
        )
    return await extract_overview(page)


async def _give_back(
    browser_manager: OptimizedPlaywrightManager, context: BrowserContext
) -> None:
    """Return the context, which also closes its page.

    release_context can block forever while another caller waits for a free
    context, so it needs its own time limit.
    """
    try:
        async with asyncio.timeout(CLEANUP_TIMEOUT_SECONDS):
            await browser_manager.release_context(context)
    except TimeoutError, PlaywrightError:
        logger.exception("Giving back the browser context of the overview failed")
