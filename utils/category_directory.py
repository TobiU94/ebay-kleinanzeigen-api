"""Keeps the category list in memory and decides when to read it again."""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from utils.category_list import Category, CategoryListUnavailable

logger = logging.getLogger(__name__)

LIST_LIFETIME = timedelta(hours=24)
RETRY_DELAY = timedelta(minutes=5)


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
        self._last_failed_at: datetime | None = None
        self._failure_reason = ""
        self._read_lock = asyncio.Lock()

    async def get(self) -> CategoryList:
        """Return the current list; read it if there is none or it is too old.

        If it can't be read, return the last list. Raises
        CategoryListUnavailable if there is none.
        """
        if self._needs_read():
            async with self._read_lock:
                # Another request may have read the list while this one waited.
                if self._needs_read():
                    await self._try_to_read()
        if self._last_list is None:
            raise CategoryListUnavailable(self._failure_reason)
        return self._last_list

    async def refresh(self) -> CategoryList:
        """Read the list now, however old the last list or failure is.

        Raises CategoryListUnavailable if that fails, even if there is an older
        list: returning it would hide that nothing was refreshed. get() still
        returns the older list.
        """
        async with self._read_lock:
            await self._try_to_read()
            if self._last_list is None or self._last_failed_at is not None:
                raise CategoryListUnavailable(self._failure_reason)
            return self._last_list

    def _needs_read(self) -> bool:
        return not self._has_current_list() and not self._failed_recently()

    def _has_current_list(self) -> bool:
        return (
            self._last_list is not None
            and self._now() - self._last_list.read_at < LIST_LIFETIME
        )

    def _failed_recently(self) -> bool:
        return (
            self._last_failed_at is not None
            and self._now() - self._last_failed_at < RETRY_DELAY
        )

    async def _try_to_read(self) -> None:
        try:
            categories = await self._read()
        except CategoryListUnavailable as exc:
            logger.warning("Reading the category list failed: %s", exc)
            self._last_failed_at = self._now()
            self._failure_reason = str(exc)
        else:
            self._last_list = CategoryList(read_at=self._now(), categories=categories)
            self._last_failed_at = None
