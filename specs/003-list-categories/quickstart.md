# Quickstart: Validate the Category List

**Feature**: [spec.md](spec.md) | **Contracts**: [categories](contracts/categories-endpoint.md), [warning](contracts/search-warning.md)

Run everything inside the devcontainer (see [CONTRIBUTING.md](../../CONTRIBUTING.md)).

## 1. Offline tests (no network, run in CI)

```sh
uv run pytest -q
```

Expected: all pass. They cover everything that depends on time or failures: the 24 hours, the 5 minutes, simultaneous requests, rejected lists.

## 2. Live checks

Start the API freshly, so that it has no list yet:

```sh
uv run uvicorn main:app --port 8000
```

| # | Request | Expected | Covers |
|---|---|---|---|
| 1 | `GET /inserate?query=Gaming%20PC&category_id=99999` as the first request | `200`, listings from many categories, `warnings` names `99999` | FR-010, FR-011 |
| 2 | `GET /categories` | `200`; `read_at` is the time of request 1 | FR-006, FR-007 |
| 3 | Compare 2 with the [website's overview](https://www.kleinanzeigen.de/s-kategorien.html) | Same number of categories (164 on 2026-12-27), same order and names | FR-001, FR-005, SC-001 |
| 4 | Look up "PCs", "Elektronik" and "Nachbarschaftshilfe" in 2 | `228` with parent `161`; `161` and `293` with different paths; `401` with the path "Nachbarschaftshilfe > Nachbarschaftshilfe" | FR-002, FR-004 |
| 5 | `GET /inserate?query=Gaming%20PC&category_id=228` | No category warning; all listing URLs contain `-228-` | FR-003, FR-010 |
| 6 | `GET /inserate?category_id=288` | No category warning; listing URLs contain `-236-` | SC-002, second entries |
| 7 | Requests 1 and 5 against `GET /inserate-detailed` | Same warnings | FR-010 |
| 8 | Search with 10 subcategory IDs from different top-level categories | Listings carry the ID searched for, except for second entries | SC-002 |
| 9 | `GET /categories?refresh=true` twice | `200`, and `read_at` is newer each time; then `GET /categories` returns the last one | FR-013 |

Checks 1, 2, 5, 6, 7 and 9 are automated and marked `integration`: `uv run pytest -q -m integration` against the running API. Record the results of the full table in [research.md](research.md).
