"""Shared fixtures for tests that run the search without a browser."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from search_endpoints import CategoryDirectoryStub

from main import app
from scrapers.inserate_ultra_optimized import UltraOptimizedScraper
from utils.performance import PageMetrics


@pytest.fixture
def stub_browser_manager() -> SimpleNamespace:
    """The parts of the browser manager the scraper reads; starts no browser."""
    return SimpleNamespace(
        max_concurrent=4,
        get_performance_metrics=lambda: {
            "contexts_in_use": 0,
            "contexts_in_pool": 0,
        },
    )


@pytest.fixture
def requested_urls(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Replace page fetching with a stub and collect the URLs it is asked for."""
    urls: list[str] = []

    async def fetch_page_stub(
        self: UltraOptimizedScraper,
        url: str,
        page_num: int,
        retry_count: int = 2,
        extra_selectors: dict[str, str] | None = None,
    ) -> tuple[list[dict], PageMetrics, dict[str, str]]:
        urls.append(url)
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
    return urls


@pytest.fixture
def directory() -> CategoryDirectoryStub:
    return CategoryDirectoryStub()


@pytest.fixture
def client(
    monkeypatch: pytest.MonkeyPatch, directory: CategoryDirectoryStub
) -> TestClient:
    """The real app with a stand-in browser manager; scrapers are stubbed."""
    monkeypatch.setattr(app.state, "browser_manager", object(), raising=False)
    monkeypatch.setattr(app.state, "category_directory", directory, raising=False)
    return TestClient(app)
