"""Fixtures shared by the offline tests and by the live tests."""

import time
from collections.abc import Callable, Iterator
from types import SimpleNamespace
from typing import Any

import httpx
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


LIVE_API_URL = "http://localhost:8000"
COOLDOWN = 5  # seconds between requests to avoid rate limiting


@pytest.fixture(scope="module")
def live_request() -> Iterator[Callable[..., dict[str, Any]]]:
    """Send a request to the running API, spaced out from the previous one."""
    with httpx.Client(base_url=LIVE_API_URL, timeout=300) as client:
        try:
            client.get("/", timeout=5).raise_for_status()
        except httpx.HTTPError:
            pytest.skip("Server not running — start with: uvicorn main:app")

        def _request(method: str, path: str, **kwargs: Any) -> dict[str, Any]:
            time.sleep(COOLDOWN)
            response = client.request(method, path, **kwargs)
            response.raise_for_status()
            return response.json()

        yield _request


@pytest.fixture(scope="module")
def get(live_request: Callable[..., dict[str, Any]]) -> Callable[..., dict[str, Any]]:
    """Send a GET request with the given query parameters to the running API."""

    def _get(path: str, **params: Any) -> dict[str, Any]:
        return live_request("GET", path, params=params)

    return _get
