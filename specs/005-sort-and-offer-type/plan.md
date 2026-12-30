# Implementation Plan: Sort Order and Offer Type for the Search Endpoints

**Branch**: `feature/005-sort-and-offer-type` | **Date**: 2026-12-30 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/005-sort-and-offer-type/spec.md`

## Summary

Add two optional parameters to `GET /inserate` and `GET /inserate-detailed`: `sort` (`recommended`, `newest`) and `offer_type` (`offers`, `wanted`). The API passes them to Kleinanzeigen as two more query parameters on the search URL it already builds (`sortingField=SORTING_DATE`, `adType=OFFER` or `adType=WANTED`). Kleinanzeigen does the sorting and filtering; the API doesn't sort or filter listings itself. Live checks showed that this gives the website's results ([research.md](research.md), R1 and R2). FastAPI rejects unsupported values on its own and names the allowed ones (R4).

## Technical Context

**Language/Version**: Python 3.14 (`.python-version`)

**Primary Dependencies**: FastAPI (request parameters and validation), Playwright/Chromium (page fetching)

**Storage**: N/A

**Testing**: pytest with `pytest-asyncio`, offline by default; live tests are marked `integration` and need a running API

**Target Platform**: Linux container; development and tests in the devcontainer

**Project Type**: Web service (scraping REST API)

**Performance Goals**: No additional requests to Kleinanzeigen compared with the same search without the options

**Constraints**: Without the options, the requested Kleinanzeigen URLs are byte-identical to today's (FR-006). The response format doesn't change (FR-009).

**Scale/Scope**: 2 endpoints; 5 changed source files, 3 new test files, no new dependencies

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against constitution v1.2.0.

| Principle | Status | How the plan meets it |
|---|---|---|
| I. Test-First | Pass | Steps 1 and 2 start with failing offline tests. Live tests (step 3) are never the only test for a behaviour. |
| II. Clean Code | Pass, with one justified deviation | Kleinanzeigen's values are named constants. New and changed parameters have type hints. Long functions: see Complexity Tracking. |
| III. SOLID | Pass | Only `utils/search_url.py` knows Kleinanzeigen's names. Routers declare and pass the parameters. |
| IV. DRY | Pass | Both endpoints use one definition per parameter and the shared URL builder. |
| V. YAGNI | Pass | Only the values the spec asks for. No price sorting. `wanted` was added at the owner's request (spec, Clarifications). |
| VI. Devcontainer | Pass | No toolchain change; all commands run in it. |
| VII. Faithful to Kleinanzeigen | Pass | Sorting and filtering are left to the website. Tests check that each option changes the result, using a search where the order differs (R2). |
| VIII. GitFlow | Pass | One feature branch from `develop`, merged back by pull request. |

**Post-design re-check**: pass, with the deviation under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/005-sort-and-offer-type/
├── spec.md
├── plan.md              # this file
├── research.md          # live findings and decisions R1–R5
├── data-model.md        # parameters and URL mapping
├── quickstart.md        # how to validate
├── contracts/
│   └── search-endpoints.md
├── checklists/
│   └── requirements.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
utils/
└── search_url.py                  # allowed values and their mapping to the URL
routers/
├── search_parameters.py           # shared definitions of sort and offer_type
├── inserate_ultra.py              # GET /inserate: accept and pass both
└── inserate_detailed_ultra.py     # GET /inserate-detailed: same
scrapers/
└── inserate_ultra_optimized.py    # pass both through to the URL builder
tests/
├── conftest.py                    # shared fixtures, moved from the category tests
├── search_endpoints.py            # NEW: shared stubs, moved from the category tests
├── test_category_param.py         # use the shared helpers
├── test_search_url.py             # URLs with the options, offline
├── test_sort_and_offer_param.py   # NEW: validation and pass-through, offline
└── test_sort_and_offer_live.py    # NEW: live checks, marked integration
README.md                          # parameters, example, changelog
CLAUDE.md                          # code map: list of shared parameters
```

**Structure Decision**: Keep the layout from feature 001, which was made for adding filters. No new source modules.

## Trajectory

```text
1. Build the URL ─► 2. Expose on both ─► 3. Check live ─► 4. Document ─► 5. Release ─► 6. DealHunter
                       endpoints                                           v0.4.0        switches it on
└────────────────────── this feature ──────────────────────┘   └────── afterwards ──────┘
```

Each step ends in a tested state. In code steps, tests come first.

### Step 1: Build the URL

- First move the helpers of the category tests to a shared place, so the new tests don't copy them (constitution IV).
- `build_search_url` gets the optional arguments `sort` and `offer_type` and adds the matching query parameters ([data-model.md](data-model.md)).
- Tests: each option alone, both together, both with all other filters, with neither query nor place; `recommended` gives the same URL as no option. The existing tests that pin today's URLs stay unchanged and pass.

**Done when**: offline tests pass (FR-002, FR-003, FR-004 and FR-006 at the URL level).

### Step 2: Expose the options on both endpoints

- Define `sort` and `offer_type` once in `routers/search_parameters.py`; both endpoints pass them through the scraper to the URL builder.
- Tests, on both endpoints:
  - Values reach the scraper; leaving them out changes nothing (FR-001, FR-003, FR-006).
  - Unsupported, empty and differently capitalised values give 422 with the allowed values, and the scraper isn't called (FR-007). These tests are written before the parameters exist (constitution I).
  - With several pages, every requested URL has both options (FR-005).
  - `min_publish_date` still works together with both, on `GET /inserate` (FR-004).
  - Listings keep the order the page has them in, across pages and on `/inserate-detailed`, and top listings stay in place and marked (FR-002, FR-008).
  - The unknown-category warning still appears (FR-010), and the response has no new fields (FR-009).
  - The API docs describe both options (FR-011).

**Done when**: offline tests pass. The feature is usable.

### Step 3: Check against the live site

- `tests/test_sort_and_offer_live.py`: SC-001 to SC-004, with pauses between requests, and one check of `GET /inserate-detailed`.
- Run [quickstart.md](quickstart.md) once by hand and record date, URLs and results in research.md.

**Done when**: live tests pass and the results are recorded.

### Step 4: Document

- README: both parameters, an example, the note about top listings, the recommendation to use `newest` with `min_publish_date`, and a changelog entry. CLAUDE.md: the list of shared parameters.

**Done when**: FR-011 is met, and offline tests and pre-commit pass. Ready for a pull request to `develop`.

### Afterwards (not part of this branch)

- **Step 5, release**: `release/0.4.0` from `develop`, merged into `main` and tagged `v0.4.0`. It bumps the version in `pyproject.toml` and `main.py`.
- **Step 6, DealHunter** (its own repository and spec 006): build the service from this fork at the `v0.4.0` commit, then send `sort=newest&offer_type=offers` with every search, including the extra one without a maximum price (its FR-013). DealHunter can already start on category search with `v0.3.0`; it doesn't have to wait for this feature.

## Risks

| Risk | Mitigation |
|---|---|
| Kleinanzeigen renames a parameter and silently ignores it. | The live tests check that the total or the order changes. |
| "Newest" looks correct although it does nothing, because the default order is the same. | The live test uses searches whose default order differs, such as "golf" in cars, and needs at least one that does (R2). |
| New listings or changing top listings between two requests make live comparisons fail. | Compare requests sent directly after each other, leave out top listings, and repeat a comparison once before it counts as failed. |
| A client uses an older version, which ignores the options without an error. | DealHunter pins the exact version (spec, Assumptions). |

## Complexity Tracking

| Deviation | Why accepted | Simpler alternative rejected because |
|---|---|---|
| Changed functions stay over 40 lines (constitution II): `ultra_optimized_scrape` and the two endpoint functions. | The feature only passes two parameters through them. Feature 001 accepted the same deviation. | Splitting them would rewrite paging and detail fetching in a feature that must not change existing searches (FR-006). That needs its own spec. |
