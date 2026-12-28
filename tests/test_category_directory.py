"""
Offline tests for keeping the category list and deciding when to read it.

Run with:
  pytest tests/test_category_directory.py -v
"""

from datetime import UTC, datetime, timedelta

import pytest

import utils.category_directory as directory_module
from utils.category_directory import CategoryDirectory
from utils.category_list import Category, CategoryListUnavailable

START = datetime(2026, 12, 27, 20, 30, tzinfo=UTC)
CATEGORIES = [
    Category(161, "Elektronik", None, "Elektronik"),
    Category(228, "PCs", 161, "Elektronik > PCs"),
]


class Clock:
    def __init__(self) -> None:
        self.time = START

    def __call__(self) -> datetime:
        return self.time

    def advance(self, **duration: float) -> None:
        self.time += timedelta(**duration)


class Reader:
    """Stands in for reading the overview; counts how often it is asked.

    Fails while `failure` holds a reason.
    """

    def __init__(self, failure: str | None = None) -> None:
        self.calls = 0
        self.failure = failure

    async def __call__(self) -> list[Category]:
        self.calls += 1
        if self.failure:
            raise CategoryListUnavailable(self.failure)
        return CATEGORIES


async def test_first_request_reads_the_list():
    read = Reader()

    category_list = await CategoryDirectory(read, Clock()).get()

    assert category_list.categories == CATEGORIES
    assert category_list.read_at == START
    assert read.calls == 1


async def test_list_is_kept_for_24_hours():
    read, clock = Reader(), Clock()
    directory = CategoryDirectory(read, clock)
    first = await directory.get()

    clock.advance(hours=24, seconds=-1)
    assert await directory.get() is first
    assert read.calls == 1

    clock.advance(seconds=1)
    second = await directory.get()
    assert second.read_at == START + timedelta(hours=24)
    assert read.calls == 2


async def test_old_list_is_returned_while_reading_fails():
    read, clock = Reader(), Clock()
    directory = CategoryDirectory(read, clock)
    old_list = await directory.get()
    clock.advance(hours=25)
    read.failure = "HTTP 403"

    assert await directory.get() is old_list
    assert old_list.read_at == START
    assert read.calls == 2

    clock.advance(minutes=5, seconds=-1)
    assert await directory.get() is old_list
    assert read.calls == 2

    clock.advance(seconds=1)
    assert await directory.get() is old_list
    assert read.calls == 3


async def test_without_a_list_the_failure_is_repeated_for_5_minutes():
    read, clock = Reader(failure="HTTP 403"), Clock()
    directory = CategoryDirectory(read, clock)
    with pytest.raises(CategoryListUnavailable, match="HTTP 403"):
        await directory.get()

    clock.advance(minutes=5, seconds=-1)
    with pytest.raises(CategoryListUnavailable, match="HTTP 403"):
        await directory.get()
    assert read.calls == 1

    clock.advance(seconds=1)
    read.failure = None
    assert (await directory.get()).categories == CATEGORIES
    assert read.calls == 2


async def test_after_a_recovery_the_list_is_kept_for_24_hours_again():
    read, clock = Reader(failure="HTTP 403"), Clock()
    directory = CategoryDirectory(read, clock)
    with pytest.raises(CategoryListUnavailable):
        await directory.get()
    clock.advance(minutes=5)
    read.failure = None
    recovered = await directory.get()

    clock.advance(hours=24, seconds=-1)
    assert await directory.get() is recovered
    assert read.calls == 2

    clock.advance(seconds=1)
    assert await directory.get() is not recovered
    assert read.calls == 3


async def test_each_failed_read_is_logged_once_with_its_reason(caplog):
    directory = CategoryDirectory(Reader(failure="HTTP 403"), Clock())

    for _ in range(2):
        with pytest.raises(CategoryListUnavailable):
            await directory.get()

    [record] = [r for r in caplog.records if r.name == directory_module.__name__]
    assert record.levelname == "WARNING"
    assert "HTTP 403" in record.getMessage()
