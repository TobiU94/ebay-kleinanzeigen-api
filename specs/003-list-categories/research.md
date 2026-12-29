# Research: List Categories

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-27

Live findings come from requests to kleinanzeigen.de on 2026-12-27.

## R1. Where do the categories come from, and how is the page built?

**Decision**: Read `https://www.kleinanzeigen.de/s-kategorien.html`. Take entries only from the category tree (`ul.treelist`), not from the whole page.

**Rationale**: The tree is part of the HTML the server sends. Each `ul.treelist > li` holds one top-level category (`h2 a`) and its subcategories (`ul > li a`). The name is the link text, the ID is the number at the end of the link (`/s-pcs/c228`). The tree has 15 top-level categories and 149 subcategories: 164 unique IDs and 164 unique paths. Every top-level category has at least one subcategory ("Nachbarschaftshilfe" has exactly one).

The page also has a hidden menu that links the 15 top-level categories a second time. Collecting all category links on the page would therefore give 179 entries with 15 duplicates.

**Alternatives considered**: The `categoryMenu` data on search result pages (found in the filter research, branch `feature/kleinanzeigen-filter-research`). It's meant for the menu of one search, and the spec names the overview as the source.

## R2. How is the page fetched?

**Decision**: With the shared browser manager, like every other page. One attempt, limited to 10 seconds in total. Anything but HTTP 200 counts as a failure.

**Rationale**: Three reads with the project's own `OptimizedPlaywrightManager` each returned 200 and all 164 entries, in 0.63 to 0.78 s, at `domcontentloaded`. 10 seconds is more than ten times that and limits how long a search can be held up. There is no retry within a read, because the spec sets the next attempt to 5 minutes later (FR-007).

Closing the page and giving the context back have a separate limit of 5 seconds. `release_context` needs the lock that a caller waiting for a free context holds, so it can block forever when all contexts are in use (reproduced on 2026-12-28 with a pool of one). If the cleanup fails or takes too long, it is logged and the result of the read still counts.

**Alternatives considered**: Plain HTTP with `httpx`. A single `curl` request also worked, but it would add a second way of fetching pages with its own headers and errors, and the constitution names Playwright for fetching.

## R3. Where is the list kept?

**Decision**: In memory, in one object created at startup and stored in `app.state`, next to the browser manager.

**Rationale**: It's the simplest design that meets the spec. A restart costs one read of under a second. The production image runs a single process (`Dockerfile`: `uvicorn` without `--workers`), so "at most one read in 24 hours" (SC-004) holds for as long as that process runs. With several worker processes, each would keep its own list and read the overview itself; the README says so.

**Alternatives considered**: A file or an external cache. They would survive restarts, but need a location, a format and handling of damaged data, for one saved request per restart.

## R4. How do simultaneous requests share one read?

**Decision**: A lock around "is the list current? if not, read it". Whoever waits checks again after getting the lock.

**Rationale**: The first request reads; the others then find a current list, or a failure less than 5 minutes old, and don't read again. If the reading request is cancelled, the next one simply takes over. A current list is returned without waiting.

**Alternatives considered**: One shared background task that all requests wait for. It does the same, but needs care so that one cancelled request doesn't cancel the read for all.

## R5. How does a search get the warning?

**Decision**: Both routers run the search and the category check at the same time and add the message to `warnings` in the response. The scraper doesn't change. `DetailedSearchResponse` gets a `warnings` field.

**Rationale**:
- The check is the same for both endpoints, so it lives in one function that returns a message or nothing.
- `GET /inserate` already has `warnings`. `GET /inserate-detailed` has none and builds its response in two places (with and without listings); both need it.
- The scraper's `WarningManager` doesn't fit. It turns warnings into general sentences such as "High priority issues affected 1 items", and keeps only three specific messages, picked in no fixed order. FR-010 requires the message to name the ID every time.

`warning_summary` stays as it is: it counts the scraper's own warnings. Its description in `schemas.py` will say so.

The warnings the scraper collects during `GET /inserate-detailed` (slow or failed pages) are still not returned there. The spec doesn't ask for them.

**Alternatives considered**: Checking inside the scraper. It would make the search scraper depend on the category list.

## R6. What does `GET /categories` answer when there is no list?

**Decision**: HTTP 503 with the reason in `detail`, as `ErrorResponse`.

**Rationale**: The endpoints already use 503 when the service can't work for the moment. A client can tell it from an empty list and try again later.

**Alternatives considered**: 502 (the source failed). Also correct, but a second code for "try again later" gives clients nothing.

**Addition (2026-12-28)**: `refresh=true` always reads and answers 503 if that fails (FR-013). It is meant for debugging, so it must not return an old list as if it were new. A minimum time between refreshes was rejected by the owner for the same reason. The risk that a client refreshes with every request is accepted; the README advises against it.

## R7. Which categories return listings with a different ID?

**Decision**: No handling; documentation only (spec, Clarifications).

**Rationale**: Eight entries under "Dienstleistungen" return listings that carry another entry's ID. The pairs are in the spec's Assumptions. The live test for SC-002 must therefore expect `236` for listings found with `288`.

## Live validation (2026-12-28)

All checks from the [quickstart](quickstart.md) passed against a freshly started API. Counts are Kleinanzeigen's `total_results`.

| # | Request | Result |
|---|---|---|
| 1 | `/inserate?query=Gaming PC&category_id=99999` as the first request | 20,748 hits, listings from several categories, warning names `99999`. The same search without a category: 20,747 hits, no warning |
| 2 | `/categories` | 164 categories; `read_at` lies within request 1, so the search had read the list |
| 3 | Comparison with `https://www.kleinanzeigen.de/s-kategorien.html` | Same 164 IDs and names in the same order |
| 4 | "PCs", "Elektronik", "Nachbarschaftshilfe" | `228` with parent `161`; `161` "Elektronik" and `293` "Dienstleistungen > Elektronik"; `401` "Nachbarschaftshilfe > Nachbarschaftshilfe" |
| 5 | `/inserate?query=Gaming PC&category_id=228` | 11,086 hits, all listings carry `228`, no warning |
| 6 | `/inserate?category_id=288` | 34,637 hits, all listings carry `236`, no warning |
| 7 | 1 and 5 on `/inserate-detailed` | 20,747 hits with the warning; 11,086 hits without |

Check 8, one subcategory each from ten top-level categories, none with a warning:

| ID | Path | Hits | ID on the listings |
|---|---|---|---|
| 216 | Auto, Rad & Boot > Autos | 728,601 | 216 |
| 172 | Elektronik > Audio & Hifi | 450,797 | 172 |
| 91 | Haus & Garten > Badezimmer | 192,095 | 91 |
| 118 | Jobs > Ausbildung | 12,243 | 118 |
| 401 | Nachbarschaftshilfe > Nachbarschaftshilfe | 6,962 | 401 |
| 289 | Dienstleistungen > Auto, Rad & Boot | 58,714 | 280 (second entry) |
| 236 | Familie, Kind & Baby > Altenpflege | 34,637 | 236 |
| 138 | Haustiere > Fische | 41,250 | 138 |
| 224 | Mode & Beauty > Beauty & Gesundheit | 482,194 | 224 |
| 269 | Unterricht & Kurse > Beauty & Gesundheit | 1,604 | 269 |

Check 9, refresh: two `/categories?refresh=true` requests in a row took 1.1 and 1.4 s and returned `read_at` 11:36:51 and 11:36:55 UTC. A plain `/categories` afterwards returned the second list in 3 ms.
