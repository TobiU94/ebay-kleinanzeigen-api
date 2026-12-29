"""
Offline tests for searches that run while other requests load detail pages.

Run with:
  pytest tests/test_search_concurrency.py -v
"""

import asyncio
from contextlib import AsyncExitStack

import pytest

from scrapers.inserate_ultra_optimized import (
    UltraOptimizedScraper,
    ultra_optimized_scrape_inserate,
)
from utils.browser import OptimizedPlaywrightManager
from utils.performance import PageMetrics

SLOTS = 10
TIME_LIMIT = 2  # seconds; a search that is still running then hangs


async def _load_detail_pages(
    manager: OptimizedPlaywrightManager, count: int, stack: AsyncExitStack
) -> None:
    """Take slots the way detail pages do, until the stack is closed."""
    done = asyncio.Event()
    loading = asyncio.Semaphore(0)

    async def load_detail_page() -> None:
        loading.release()
        await done.wait()

    async def finish() -> None:
        done.set()
        await asyncio.gather(*pages)

    pages = [
        asyncio.create_task(manager.execute_with_semaphore(load_detail_page()))
        for _ in range(count)
    ]
    stack.push_async_callback(finish)
    for _ in range(count):
        await loading.acquire()


async def test_multi_page_search_finishes_while_detail_pages_use_all_slots(
    requested_urls,
):
    manager = OptimizedPlaywrightManager(max_concurrent=SLOTS)
    async with AsyncExitStack() as stack:
        await _load_detail_pages(manager, SLOTS, stack)

        search = ultra_optimized_scrape_inserate(manager, query="PC", page_count=3)
        response = await asyncio.wait_for(search, TIME_LIMIT)

    assert response["pages_fetched"] == 3
    assert [listing["adid"] for listing in response["results"]] == ["1", "2", "3"]


async def test_pages_load_in_parallel_with_only_one_slot_free(
    monkeypatch: pytest.MonkeyPatch,
):
    # Pages 2 to 4 only finish once all three are loading.
    all_loading = asyncio.Barrier(3)

    async def fetch_page_stub(
        self: UltraOptimizedScraper,
        url: str,
        page_num: int,
        retry_count: int = 2,
        extra_selectors: dict[str, str] | None = None,
    ) -> tuple[list[dict], PageMetrics, dict[str, str]]:
        if page_num > 1:
            await all_loading.wait()
        metrics = PageMetrics(
            page_number=page_num,
            url=url,
            start_time=0.0,
            end_time=0.1,
            success=True,
            retry_count=0,
            results_count=1,
        )
        return [{"adid": str(page_num)}], metrics, {}

    monkeypatch.setattr(
        UltraOptimizedScraper, "ultra_optimized_fetch_page", fetch_page_stub
    )
    manager = OptimizedPlaywrightManager(max_concurrent=SLOTS)
    async with AsyncExitStack() as stack:
        await _load_detail_pages(manager, SLOTS - 1, stack)

        search = ultra_optimized_scrape_inserate(manager, query="PC", page_count=4)
        response = await asyncio.wait_for(search, TIME_LIMIT)

    assert len(response["results"]) == 4
