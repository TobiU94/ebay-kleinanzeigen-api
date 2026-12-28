"""
Offline tests for keeping the category list and deciding when to read it.

Run with:
  pytest tests/test_category_directory.py -v
"""

from datetime import UTC, datetime, timedelta

from utils.category_directory import CategoryDirectory
from utils.category_list import Category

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
    """Stands in for reading the overview; counts how often it is asked."""

    def __init__(self) -> None:
        self.calls = 0

    async def __call__(self) -> list[Category]:
        self.calls += 1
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
