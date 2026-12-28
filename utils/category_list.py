"""Builds the list of Kleinanzeigen categories and checks that it is complete."""

import re
from collections.abc import Hashable, Iterable
from dataclasses import dataclass

PATH_SEPARATOR = " > "

# Category links end in the ID, e.g. /s-pcs/c228. IDs start at 1, as in the
# category_id parameter of the search endpoints.
_CATEGORY_ID_IN_LINK = re.compile(r"/c([1-9][0-9]*)$")


class CategoryListUnavailable(Exception):
    """No complete category list could be read; the text is the reason."""


@dataclass(frozen=True)
class Category:
    id: int
    name: str
    parent_id: int | None
    path: str


@dataclass(frozen=True)
class OverviewEntry:
    """One entry as read from the page; a missing part is None."""

    link: str | None
    name: str | None


@dataclass(frozen=True)
class OverviewGroup:
    """A top-level entry with the entries below it."""

    top: OverviewEntry
    subcategories: list[OverviewEntry]


def build_categories(groups: list[OverviewGroup]) -> list[Category]:
    """Return all categories in website order, each subcategory after its parent.

    Raises CategoryListUnavailable if the list is incomplete, so that a partial
    list is never mistaken for the full one.
    """
    if not groups:
        raise CategoryListUnavailable("the overview contains no categories")

    categories: list[Category] = []
    for group in groups:
        top = _to_category(group.top, parent=None)
        if not group.subcategories:
            raise CategoryListUnavailable(f"category {top.name!r} has no subcategories")
        categories.append(top)
        categories.extend(
            _to_category(entry, parent=top) for entry in group.subcategories
        )

    _reject_duplicates("category ID", (category.id for category in categories))
    _reject_duplicates("category path", (category.path for category in categories))
    return categories


def _to_category(entry: OverviewEntry, parent: Category | None) -> Category:
    id_match = _CATEGORY_ID_IN_LINK.search(entry.link or "")
    if not id_match:
        raise CategoryListUnavailable(f"category {entry.name!r} has no ID")
    category_id = int(id_match[1])
    if not entry.name:
        raise CategoryListUnavailable(f"category {category_id} has no name")

    if parent is None:
        return Category(category_id, entry.name, None, entry.name)
    path = f"{parent.path}{PATH_SEPARATOR}{entry.name}"
    return Category(category_id, entry.name, parent.id, path)


def _reject_duplicates(label: str, values: Iterable[Hashable]) -> None:
    seen = set()
    for value in values:
        if value in seen:
            raise CategoryListUnavailable(f"{label} {value!r} occurs twice")
        seen.add(value)
