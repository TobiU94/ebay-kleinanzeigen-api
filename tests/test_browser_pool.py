"""
Offline tests for sharing a limited number of browser contexts.

Run with:
  pytest tests/test_browser_pool.py -v
"""

import asyncio

import pytest

from utils import browser as browser_module
from utils.browser import OptimizedPlaywrightManager

TIME_LIMIT = 1  # seconds; a caller that is still waiting then hangs


class ContextStub:
    """Stands in for a browser context; its cleanup can be made to fail."""

    def __init__(self) -> None:
        self.pages: list[object] = []
        self.cleanup_fails = False

    async def clear_cookies(self) -> None:
        await asyncio.sleep(0)
        if self.cleanup_fails:
            raise RuntimeError("cleanup broke")

    async def close(self) -> None:
        pass


@pytest.fixture(autouse=True)
def no_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    async def new_context(browser: object, user_agent: str) -> ContextStub:
        await asyncio.sleep(0)
        return ContextStub()

    monkeypatch.setattr(browser_module, "_new_context", new_context)


async def test_caller_waits_for_a_context_until_one_is_released():
    manager = OptimizedPlaywrightManager(max_contexts=1)
    context = await manager.get_context()
    waiting = asyncio.create_task(manager.get_context())
    await asyncio.sleep(0.01)
    assert not waiting.done()

    await asyncio.wait_for(manager.release_context(context), TIME_LIMIT)

    await asyncio.wait_for(waiting, TIME_LIMIT)


async def test_more_callers_than_contexts_all_finish_within_the_limit():
    manager = OptimizedPlaywrightManager(max_contexts=3)
    in_use = most_in_use = 0

    async def load_page() -> None:
        nonlocal in_use, most_in_use
        context = await manager.get_context()
        in_use += 1
        most_in_use = max(most_in_use, in_use)
        await asyncio.sleep(0.001)
        in_use -= 1
        await manager.release_context(context)

    loads = asyncio.gather(*(load_page() for _ in range(20)))
    await asyncio.wait_for(loads, TIME_LIMIT)

    assert most_in_use == 3


async def test_failed_context_creation_does_not_use_up_a_context(monkeypatch):
    manager = OptimizedPlaywrightManager(max_contexts=1)

    async def failing_creation(browser: object, user_agent: str) -> None:
        raise RuntimeError("creation broke")

    with monkeypatch.context() as patch:
        patch.setattr(browser_module, "_new_context", failing_creation)
        with pytest.raises(RuntimeError, match="creation broke"):
            await manager.get_context()

    await asyncio.wait_for(manager.get_context(), TIME_LIMIT)


async def test_failed_cleanup_does_not_use_up_a_context():
    manager = OptimizedPlaywrightManager(max_contexts=1)
    context = await manager.get_context()
    context.cleanup_fails = True

    with pytest.raises(RuntimeError, match="cleanup broke"):
        await manager.release_context(context)

    await asyncio.wait_for(manager.get_context(), TIME_LIMIT)


async def test_cancelled_caller_does_not_use_up_a_context():
    manager = OptimizedPlaywrightManager(max_contexts=1)
    context = await manager.get_context()
    waiting = asyncio.create_task(manager.get_context())
    await asyncio.sleep(0.01)
    waiting.cancel()
    await asyncio.wait([waiting])

    await asyncio.wait_for(manager.release_context(context), TIME_LIMIT)

    await asyncio.wait_for(manager.get_context(), TIME_LIMIT)


async def test_context_released_twice_is_not_shared():
    manager = OptimizedPlaywrightManager(max_contexts=1)
    context = await manager.get_context()
    await manager.release_context(context)
    await manager.release_context(context)

    await manager.get_context()
    waiting = asyncio.create_task(manager.get_context())
    await asyncio.sleep(0.01)

    assert not waiting.done()
    waiting.cancel()
