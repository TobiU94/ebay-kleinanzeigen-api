"""
Offline tests for keeping the category list and deciding when to read it.

Run with:
  pytest tests/test_category_directory.py -v
"""

import asyncio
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
        await asyncio.sleep(0)  # let simultaneous requests run, as a real read does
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


@pytest.mark.parametrize("failure", [None, "HTTP 403"])
async def test_simultaneous_requests_share_one_read(failure):
    read = Reader(failure)
    directory = CategoryDirectory(read, Clock())

    results = await asyncio.gather(
        *(directory.get() for _ in range(10)), return_exceptions=True
    )

    assert read.calls == 1
    if failure:
        assert [str(result) for result in results] == [failure] * 10
    else:
        assert [result.categories for result in results] == [CATEGORIES] * 10


async def test_next_request_reads_when_the_reading_one_is_cancelled():
    calls = 0
    reading = asyncio.Event()

    async def read() -> list[Category]:
        nonlocal calls
        calls += 1
        if calls == 1:
            reading.set()
            await asyncio.Event().wait()
        return CATEGORIES

    directory = CategoryDirectory(read, Clock())
    first = asyncio.create_task(directory.get())
    await reading.wait()
    second = asyncio.create_task(directory.get())
    await asyncio.sleep(0)
    assert calls == 1

    first.cancel()

    category_list = await asyncio.wait_for(second, timeout=1)
    assert category_list.categories == CATEGORIES
    assert calls == 2


async def test_refresh_reads_despite_a_current_list():
    read, clock = Reader(), Clock()
    directory = CategoryDirectory(read, clock)
    await directory.get()
    clock.advance(seconds=1)

    refreshed = await directory.refresh()

    assert read.calls == 2
    assert refreshed.read_at == START + timedelta(seconds=1)
    assert await directory.get() is refreshed


async def test_refresh_reads_despite_a_recent_failure():
    read = Reader(failure="HTTP 403")
    directory = CategoryDirectory(read, Clock())
    with pytest.raises(CategoryListUnavailable):
        await directory.get()
    read.failure = None

    assert (await directory.refresh()).categories == CATEGORIES
    assert read.calls == 2


async def test_failed_refresh_raises_but_keeps_the_old_list():
    read = Reader()
    directory = CategoryDirectory(read, Clock())
    old_list = await directory.get()
    read.failure = "HTTP 403"

    for _ in range(2):
        with pytest.raises(CategoryListUnavailable, match="HTTP 403"):
            await directory.refresh()

    assert read.calls == 3
    assert await directory.get() is old_list


async def test_simultaneous_refreshes_read_one_after_another():
    calls = running = most_running = 0

    async def read() -> list[Category]:
        nonlocal calls, running, most_running
        calls += 1
        running += 1
        most_running = max(most_running, running)
        await asyncio.sleep(0)
        running -= 1
        return CATEGORIES

    directory = CategoryDirectory(read, Clock())

    await asyncio.gather(*(directory.refresh() for _ in range(3)))

    assert calls == 3
    assert most_running == 1
