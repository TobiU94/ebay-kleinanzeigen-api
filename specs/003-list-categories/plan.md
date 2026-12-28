# Implementation Plan: List Categories

**Branch**: `feature/003-list-categories` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/003-list-categories/spec.md`

## Summary

Add `GET /categories`, which returns all Kleinanzeigen categories with ID, name, parent and path. The API reads them from Kleinanzeigen's category overview with its existing browser, checks that the list is complete, and keeps it in memory for 24 hours. Both search endpoints use the same list to warn about a `category_id` that isn't in it; the search and the check run at the same time. Live reads took under a second and returned all 164 categories ([research.md](research.md), R1–R2).

## Technical Context

**Language/Version**: Python 3.14 (`.python-version`)

**Primary Dependencies**: FastAPI, Playwright/Chromium. No new ones.

**Storage**: In memory, per process (R3)

**Testing**: pytest with `pytest-asyncio`; live tests are marked `integration` and excluded by default

**Target Platform**: Linux container, one process

**Project Type**: Web service (scraping REST API)

**Performance Goals**: At most one read of the overview per 24 hours, or per 5 minutes while it fails, per running process (SC-004). No extra request for searches without a category.

**Constraints**: Reading the overview takes at most 10 seconds, then counts as failed (R2). Search results don't change (SC-005).

**Scale/Scope**: 1 new endpoint, 2 changed ones, about 164 categories

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against constitution v1.2.0.

| Principle | Status | How the plan meets it |
|---|---|---|
| I. Test-First | Pass | Every step starts with failing offline tests. The page is tested through a saved copy, time through a replaceable clock. |
| II. Clean Code | Pass, with one justified deviation | Small typed units; URL, selectors and limits are named constants. Failed reads are logged. Long functions: see Complexity Tracking. |
| III. SOLID | Pass | Reading the page, checking the list, keeping it and answering requests are separate units. The directory gets its reader and clock passed in. |
| IV. DRY | Pass | One category list and one check for both search endpoints; the base URL is reused from `utils/search_url.py`. |
| V. YAGNI | Pass | No file cache, settings, search or paging for categories. |
| VI. Devcontainer | Pass | No toolchain changes. |
| VII. Faithful to Kleinanzeigen | Pass | The list is the website's, including second entries. The warning adds information but changes no results. |
| VIII. GitFlow | Pass | Work is on `feature/003-list-categories`, pull request to `develop`. |

**Post-design re-check**: pass, with the deviation below.

**Merge condition**: Tests, lint and the builds of the devcontainer and the production image must pass in CI before the merge. This feature had to wait for feature 004 to add those checks; it has been in `develop` since 2026-12-28, and GitHub now enforces them.

## Project Structure

### Documentation (this feature)

```text
specs/003-list-categories/
├── spec.md
├── plan.md              # this file
├── research.md          # findings and decisions R1–R7
├── data-model.md        # category, list, when the list is read
├── quickstart.md        # how to validate
├── contracts/
│   ├── categories-endpoint.md
│   └── search-warning.md
├── checklists/
│   └── requirements.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
utils/
├── category_list.py               # NEW: category, paths, completeness check; no browser
└── category_directory.py          # NEW: keeps the list, decides when to read
scrapers/
└── category_overview.py           # NEW: loads the overview, takes the entries from it
routers/
├── categories.py                  # NEW: GET /categories
├── category_check.py              # NEW: warning for unknown IDs, shared by both searches
├── search_parameters.py           # category_id description points to GET /categories
├── inserate_ultra.py              # run the check with the search, add the warning
└── inserate_detailed_ultra.py     # same
schemas.py                         # category models; warnings on the detailed search
main.py                            # create the directory at startup, register the router
tests/
├── fixtures/category_overview.html  # NEW: saved copy of the overview, trimmed
├── test_category_list.py            # NEW
├── test_category_overview.py        # NEW
├── test_category_directory.py       # NEW
├── test_categories_endpoint.py      # NEW
├── test_category_param.py           # extended: the warning on both endpoints
└── test_categories_live.py          # NEW: marked integration
README.md, CLAUDE.md
```

**Structure Decision**: Keep the existing layout. The new files follow its split: `scrapers/` talks to the website, `utils/` holds logic that runs without a browser, `routers/` answers requests.

## Trajectory

```text
1. Read the ─► 2. Keep the ─► 3. GET /categories ─► 4. Warn in ─► 5. Check live ─► 6. Document
   overview       list           (US1, US2, US3       searches      (matches the     (ready for PR)
                                  usable)             (US4)          website)
```

Each step ends in a tested state. After step 3, the bot can already use the list; step 4 builds on it but changes nothing in it.

### Step 1: Read the overview

- Save a trimmed copy of the overview as a fixture. Keep the hidden menu, because it repeats the top-level categories (R1).
- Take the entries from the category tree, build parents and paths, and check completeness ([data-model.md](data-model.md)).
- Load the live page through the browser manager. Timeout, browser errors, a status other than 200 and an incomplete list all become one "unavailable" error with a reason.

**Done when**: the fixture gives the expected categories in website order, and each completeness rule has a test that rejects a broken list (FR-001 to FR-005, FR-008).

### Step 2: Keep the list

- The directory returns the current list, reads a new one or falls back, as in the table in [data-model.md](data-model.md).

**Done when**: tests with a stub reader and a fixed clock cover every row of that table, and ten simultaneous requests cause one read (FR-007, FR-008, SC-004).

### Step 3: Offer `GET /categories`

- Create the directory at startup, add the response models and the router ([contract](contracts/categories-endpoint.md)).

**Done when**: offline tests pass for the 200 and both 503 cases, and `/` lists the endpoint (FR-001, FR-006, FR-008).

### Step 3b: Refresh on request (added 2026-12-28)

- `CategoryDirectory` gets a `refresh()` that always reads, under the same lock. `GET /categories` calls it for `refresh=true`.

**Done when**: offline tests show that a refresh reads despite a current list and despite a recent failure, and that a failed one gives 503 but keeps the old list (FR-013).

### Step 4: Warn about unknown IDs

- One shared check returns the message or nothing. Both searches run it at the same time as the search ([contract](contracts/search-warning.md)).
- `GET /inserate-detailed` gets the `warnings` field, also when it finds no listings. It fetches the details while the check is still running and waits for the check only when it builds the response. `detail_phase_time` is measured directly, so that waiting for the check never counts as detail time. `time_taken` stays the total elapsed time and includes the wait.
- If the search fails, both endpoints answer and log at once, exactly as today, and cancel the check. A cancelled check doesn't count as a failed read.
- Existing tests that search with a `category_id` get a stub directory.
- The description of `category_id` in the API docs points to `GET /categories` and mentions the warning (FR-012).

**Done when**: on both endpoints, offline tests cover each row of the contract's table; a search without a category doesn't touch the list; and the check doesn't wait for the search to finish (FR-010, FR-011, SC-005, SC-006).

### Step 5: Check against the live site

- Add the `integration` tests and go through the [quickstart](quickstart.md) once by hand. Record the counts in research.md (constitution VII).

**Done when**: all quickstart checks pass (SC-001, SC-002).

### Step 6: Document

- README: the new endpoint; the way from the list to a search, in place of reading the ID from a URL; the warning; listings with a different ID; one list per process; a changelog entry in a new unreleased section. How to read an ID from a URL moves to the `POST /convert-url` section, which refers to it.
- CLAUDE.md: code map.

**Done when**: FR-012 and SC-003 are met; the branch is ready for a pull request to `develop`.

## Risks

| Risk | Mitigation |
|---|---|
| Kleinanzeigen changes the overview page. | The completeness check rejects a broken list, the old one stays in use, and the log names the reason. The live test shows it. |
| Categories disappear from the page without a trace. | Accepted (spec, Assumptions). |
| Kleinanzeigen blocks the API. | One read a day, and 5 minutes between failed attempts. `refresh=true` has no limit (owner's decision); the README says to use it for debugging only. |
| The first category search of the day waits for the list. | Both run at the same time; a read takes under a second and is cut off after 10. |
| The browser pool locks up when all 20 contexts are in use. This bug exists today (`OptimizedPlaywrightManager.get_context` waits for a free context while holding the lock that returning one needs). | The time limit of a read covers waiting for a context. Giving the context back can block on the same lock, so it has its own time limit; otherwise the directory's lock would stay held and even an old list couldn't be returned. The bug affects every endpoint that uses the browser and needs its own fix. |

## Complexity Tracking

| Deviation | Why accepted | Simpler alternative rejected because |
|---|---|---|
| The two endpoint functions stay over 40 lines (constitution II). | They only gain the call to the shared check. | Splitting them would rewrite the detail fetching in a feature that must not change existing searches (SC-005). |
