"""Keeps the category list in memory and decides when to read it again."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from utils.category_list import Category

LIST_LIFETIME = timedelta(hours=24)


@dataclass(frozen=True)
class CategoryList:
    """All categories with the time they were read from Kleinanzeigen."""

    read_at: datetime
    categories: list[Category]


class CategoryDirectory:
    """The category list of the running API.

    `read` fetches the categories, `now` returns the current UTC time.
    """

    def __init__(
        self,
        read: Callable[[], Awaitable[list[Category]]],
        now: Callable[[], datetime],
    ) -> None:
        self._read = read
        self._now = now
        self._last_list: CategoryList | None = None

    async def get(self) -> CategoryList:
        """Return the current list; read it if there is none or it is too old."""
        if self._last_list is None or self._is_outdated(self._last_list):
            categories = await self._read()
            self._last_list = CategoryList(read_at=self._now(), categories=categories)
        return self._last_list

    def _is_outdated(self, category_list: CategoryList) -> bool:
        return self._now() - category_list.read_at >= LIST_LIFETIME
