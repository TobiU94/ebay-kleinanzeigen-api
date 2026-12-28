# Quickstart: Validate the Category Filter

**Feature**: [spec.md](spec.md) | **Contract**: [contracts/search-endpoints.md](contracts/search-endpoints.md)

## Prerequisites

- The devcontainer from [`.devcontainer/`](../../.devcontainer/) (see [CONTRIBUTING.md](../../CONTRIBUTING.md)). It has Python, `uv`, all dependencies and Chromium installed; run every command below inside it. Native Windows can't install the dependencies (`uvloop`).

## 1. Offline tests (no network, run in CI)

```sh
uv run pytest -q
```

Expected: all tests pass, including the new URL-builder and parameter tests.

## 2. Live checks against Kleinanzeigen

Start the API:

```sh
uv run uvicorn main:app --port 8000
```

Listings are under `results` on `GET /inserate` and under `data` on `GET /inserate-detailed`. Both responses report Kleinanzeigen's hit count as `total_results`.

Run each request and compare with the expected outcome. Counts change over time; what matters is how they relate to each other.

| # | Request | Expected | Covers |
|---|---|---|---|
| 1 | `GET /inserate?query=Gaming%20PC` | Same as before this feature (listings from all categories). | FR-003 |
| 2 | `GET /inserate?query=Gaming%20PC&category_id=228` | Every `results[].url` ends in `-228-<number>`. | FR-002, SC-001 |
| 3 | `GET /inserate?query=Gaming%20PC&category_id=228&location=Weilburg&radius=200&max_price=600&page_count=2` | Listings from 2 pages (about 50), all URLs `-228-…`, all prices ≤ 600; `total_results` lower than the same request without `max_price`. | FR-004, FR-005 |
| 4 | Same as 3, but `radius=10` | `total_results` far lower than in 3 (around 13 at the time of research). | FR-004 |
| 5 | `GET /inserate?category_id=228` | Listings, all `-228-…`. | category without search term |
| 6 | `GET /inserate?query=Gaming%20PC&category_id=99999` | `200`, listings from many categories, no error. | FR-009 |
| 7 | `GET /inserate?category_id=abc`, `…=0`, `…=-5` | `422` naming `category_id`. | FR-008 |
| 8 | Requests 2 and 7 against `GET /inserate-detailed` | Same outcomes as on `/inserate` (this endpoint lists them under `data` instead of `results`). | FR-011 |
| 9 | Request 2 and the same request without `category_id` | Same `pages_fetched`. Note both `time_taken` values as an indication only; response times vary too much for a limit. | SC-005 |
| 10 | `GET /inserate?query=Gaming%20PC&location=Weilburg&radius=200` three times: with `category_id=228`, with `category_id=161` (Elektronik, the parent of 228), and without a category | `total_results` rises in that order. Don't check listing URLs for `-161-`: they carry the subcategory's ID (research R6). | FR-002, top-level category |

Example for request 3:

```sh
curl -s "http://localhost:8000/inserate?query=Gaming%20PC&category_id=228&location=Weilburg&radius=200&max_price=600&page_count=2" \
  | python -c "import json,sys; r=json.load(sys.stdin); d=r['results']; print(r.get('total_results'), len(d), all('-228-' in x['url'] for x in d))"
```

Expected output: the hit count (around 2,900 at the time of research), then about `50 True` (the listing count can be a little higher when top ads are included).

The automated versions of checks 2, 3, 6, 8 and 10 are marked `integration` and run with `uv run pytest -m integration` against the running API.

## 3. Compare with the website (SC-002)

Open `https://www.kleinanzeigen.de/s-preis::600/s-seite:1/c228?keywords=Gaming+PC&locationStr=Weilburg&radius=200` and the website's own search for the same filters (PCs, Weilburg, 200 km, up to 600 €). The two "… von N" counts, and the API's `total_results` for request 3, must match when loaded within a minute.
