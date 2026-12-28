"""Reads all categories from Kleinanzeigen's category overview."""

from playwright.async_api import Page

from utils.category_list import OverviewEntry, OverviewGroup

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
