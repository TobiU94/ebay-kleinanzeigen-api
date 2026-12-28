"""
Live integration tests for the category list and the warning about unknown
categories (specs/003-list-categories/quickstart.md, checks 1, 2, 5, 6, 7 and 9).

Requires the server to be running:
  uvicorn main:app

Run with:
  pytest tests/test_categories_live.py -v -m integration
"""

import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest

pytestmark = pytest.mark.integration

BASE_URL = "http://localhost:8000"
COOLDOWN = 5  # seconds between requests to avoid rate limiting

PCS = 228
UNKNOWN_CATEGORY = 99999
# "Dienstleistungen > Altenpflege" returns the listings of
# "Familie, Kind & Baby > Altenpflege".
SECOND_ENTRY, FIRST_ENTRY = 288, 236

Get = Callable[..., dict[str, Any]]


@pytest.fixture(scope="module")
def get() -> Get:
    """Send a request to the API, spaced out from the previous one."""
    with httpx.Client(base_url=BASE_URL, timeout=300) as client:
        try:
            client.get("/", timeout=5).raise_for_status()
        except httpx.HTTPError:
            pytest.skip("Server not running — start with: uvicorn main:app")

        def _get(path: str, **params: Any) -> dict[str, Any]:
            time.sleep(COOLDOWN)
            response = client.get(path, params=params)
            response.raise_for_status()
            return response.json()

        yield _get


@pytest.mark.parametrize(
    ("path", "listings_key"), [("/inserate", "results"), ("/inserate-detailed", "data")]
)
def test_only_an_unknown_category_gives_a_warning(get, path, listings_key):
    unknown = get(path, query="Gaming PC", category_id=UNKNOWN_CATEGORY)
    known = get(path, query="Gaming PC", category_id=PCS)

    assert unknown[listings_key]
    [warning] = [w for w in unknown["warnings"] if "GET /categories" in w]
    assert str(UNKNOWN_CATEGORY) in warning

    assert known[listings_key]
    assert all(f"-{PCS}-" in listing["url"] for listing in known[listings_key])
    assert not [w for w in known.get("warnings", []) if "GET /categories" in w]


def test_category_list_is_complete_and_current(get):
    response = get("/categories")

    paths = {c["id"]: c["path"] for c in response["categories"]}
    assert len(paths) == len(response["categories"]) > 100
    assert paths[PCS] == "Elektronik > PCs"
    age = datetime.now(UTC) - datetime.fromisoformat(response["read_at"])
    assert timedelta(0) <= age < timedelta(hours=24)


def test_refresh_reads_the_list_again_every_time(get):
    first = get("/categories", refresh=True)
    second = get("/categories", refresh=True)

    read_at = [datetime.fromisoformat(r["read_at"]) for r in (first, second)]
    assert read_at[0] < read_at[1]
    assert get("/categories")["read_at"] == second["read_at"]


def test_second_entry_returns_the_listings_of_the_first(get):
    response = get("/inserate", category_id=SECOND_ENTRY)

    assert response["results"]
    assert all(f"-{FIRST_ENTRY}-" in listing["url"] for listing in response["results"])
    assert not [w for w in response.get("warnings", []) if "GET /categories" in w]
