"""Stubs for tests that run on both search endpoints without a browser."""

from datetime import UTC, datetime
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

import routers.inserate_detailed_ultra as detailed_router
import routers.inserate_ultra as inserate_router
from utils.category_directory import CategoryList
from utils.category_list import Category, CategoryListUnavailable

ENDPOINTS = [
    pytest.param("/inserate", inserate_router, id="inserate"),
    pytest.param("/inserate-detailed", detailed_router, id="inserate-detailed"),
]
on_every_search_endpoint = pytest.mark.parametrize(("path", "router"), ENDPOINTS)


class CategoryDirectoryStub:
    """Knows only category 228; counts how often it is asked."""

    def __init__(self) -> None:
        self.requests = 0
        self.available = True

    async def get(self) -> CategoryList:
        self.requests += 1
        if not self.available:
            raise CategoryListUnavailable("HTTP 403")
        return CategoryList(
            read_at=datetime(2026, 12, 27, tzinfo=UTC),
            categories=[Category(228, "PCs", 161, "Elektronik > PCs")],
        )


def stub_search(
    monkeypatch: pytest.MonkeyPatch, router: ModuleType
) -> list[dict[str, Any]]:
    """Replace the router's search scraper and record the arguments of each call."""
    calls: list[dict[str, Any]] = []

    async def search_stub(**kwargs: Any) -> dict[str, Any]:
        calls.append(kwargs)
        return {
            "success": True,
            "results": [],
            "unique_results": 0,
            "time_taken": 0.1,
            "performance_metrics": {},
        }

    monkeypatch.setattr(router, "ultra_optimized_scrape_inserate", search_stub)
    return calls


def fake_request(directory: object) -> SimpleNamespace:
    """A request for calling an endpoint directly, without HTTP."""
    state = SimpleNamespace(browser_manager=object(), category_directory=directory)
    return SimpleNamespace(app=SimpleNamespace(state=state))
