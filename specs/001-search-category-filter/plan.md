# Implementation Plan: Category Filter for Search Requests

**Branch**: `feature/001-search-category-filter` | **Date**: 2026-12-10, revised 2026-12-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-search-category-filter/spec.md`

## Summary

Add an optional `category_id` parameter to `GET /inserate` and `GET /inserate-detailed`. When it's set, the API appends `/c{category_id}` to the Kleinanzeigen search URL it already builds; nothing else in the URL changes. Live research showed this one segment is enough: Kleinanzeigen then applies the category together with the search term, location, radius, price and paging, with exactly the same result counts as its own search form ([research.md](research.md), R1–R3). Unknown IDs need no handling, because Kleinanzeigen redirects to the uncategorized search, which is the behaviour the spec asks for (R4). `POST /convert-url` stays unchanged: reporting the category there is deferred (spec, Clarifications 2026-12-27), so this feature doesn't depend on feature 002.

## Technical Context

**Language/Version**: Python ≥ 3.14 (`pyproject.toml`)

**Primary Dependencies**: FastAPI (request parameters and validation), Playwright/Chromium (page fetching, follows redirects)

**Storage**: N/A

**Testing**: pytest with `pytest-asyncio`; tests marked `integration` need a running API and are skipped by default (`addopts = -m "not integration"`). CI runs `uv run pytest -q`.

**Target Platform**: Linux container (Docker image, GitHub Actions). Development and local test runs use the devcontainer (`.devcontainer/`); native Windows can't install the dependencies (`uvloop`).

**Project Type**: Web service (scraping REST API)

**Performance Goals**: A category search makes no more Kleinanzeigen requests than the same search without a category (SC-005).

**Constraints**: Searches without `category_id` must produce byte-identical Kleinanzeigen URLs to today's (FR-003).

**Scale/Scope**: 2 endpoints; 2 new and 3 changed source files; no new dependencies.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against constitution v1.2.0.

| Principle | Status | How the plan meets it |
|---|---|---|
| I. Test-First | Pass | Each code step starts with failing offline tests; Step 1, a refactoring, starts with tests that pin today's URLs. Live checks are marked `integration` (Step 4) and are never the only test for a behaviour. |
| II. Clean Code | Pass, with one justified deviation | New code is one small, typed, pure function plus one parameter per endpoint. The Kleinanzeigen base URL becomes a named constant. Both routers currently answer unexpected errors with a 500 without logging them; since this feature changes these functions, they start logging (Step 3). `/inserate-detailed` also drops a listing silently when fetching its details fails unexpectedly; it starts logging that too, without changing the response. Missing type hints are completed on the functions this feature changes, not across the project. Long functions: see Complexity Tracking. |
| III. SOLID | Pass | URL building moves out of the page-fetching loop into its own unit (`utils/search_url.py`); routers only declare and pass the parameter. |
| IV. DRY | Pass | Both endpoints use the one shared URL builder and the one shared definition of `category_id`. |
| V. YAGNI | Pass | One optional parameter; no name lookup, category list or new dependencies. |
| VI. Devcontainer | Pass | The devcontainer is in `develop` and in this branch. All test commands run in it. |
| VII. Faithful to Kleinanzeigen | Pass | Behaviour mirrors the website, including unknown categories (R4). Live checks are in research.md; tests check that filters change the result count (R3). |
| VIII. GitFlow | Pass | Work is on `feature/001-search-category-filter`, branched from `develop`, merged back by pull request. |

**Post-design re-check**: pass, with the deviation recorded under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-search-category-filter/
├── spec.md
├── plan.md              # this file
├── research.md          # live findings R1–R8
├── data-model.md        # request field and URL shapes
├── quickstart.md        # how to validate
├── contracts/
│   └── search-endpoints.md
├── checklists/
│   └── requirements.md
└── tasks.md             # implementation tasks
```

### Source Code (repository root)

```text
utils/
└── search_url.py                  # NEW: build_search_url(); pure function, no browser
scrapers/
└── inserate_ultra_optimized.py    # use build_search_url(); pass category_id through
routers/
├── search_parameters.py           # NEW: the shared definition of category_id
├── inserate_ultra.py              # GET /inserate: new category_id parameter; log errors
└── inserate_detailed_ultra.py     # GET /inserate-detailed: same
tests/
├── conftest.py                    # NEW: stubs for page fetching and browser manager
├── test_search_url.py             # NEW: URL builder, offline
├── test_category_param.py         # NEW: validation and pass-through to every page, offline
└── test_category_live.py          # NEW: live checks, marked integration
README.md                          # parameter docs, example, changelog
```

**Structure Decision**: Keep the existing single-project layout. Two small new modules hold what both endpoints share: `utils/search_url.py` the URL logic, which can then be tested without a browser, and `routers/search_parameters.py` the definition of `category_id`, so neither endpoint depends on the other's file.

## Trajectory

```text
1. Extract URL builder ─► 2. Add category ─► 3. Expose on both endpoints ─► 4. Check live ─► 5. Document
   (no behaviour change)     to the URL         (feature works: US1, 2, 4)     (matches site)    (ready for PR)
```

Each step ends in a working, tested state, so the work can stop or be reviewed after any of them. Tests come first in every code step (constitution I).

### Step 1: Extract the URL builder (no behaviour change)

- First write tests (`tests/test_search_url.py`) that pin today's URLs exactly for: nothing set; query only; all filters; min price only; max price only; page 1 and page 3; a query with umlauts and special characters.
- Add `build_search_url(query, location, radius, min_price, max_price, page) -> str` in `utils/search_url.py`, taking over the logic now inline in `UltraOptimizedScraper.ultra_optimized_scrape` (the block starting at the comment `# Build URLs efficiently`, [scrapers/inserate_ultra_optimized.py:590-615](../../scrapers/inserate_ultra_optimized.py#L590-L615)).
- The scraper calls it once per page with the concrete page number.

**Done when**: all offline tests pass and the URLs are the same as before. This guards FR-003 before anything new is added.

### Step 2: Add the category to the URL

- `build_search_url` gains `category_id: int | None = None` and appends `/c{category_id}` after the page segment when it is set (data-model.md, "Search URL").
- Tests: the research URLs are reproduced exactly, e.g. `query="Gaming PC", location="Weilburg", radius=200, max_price=600, page=2, category_id=228` gives `https://www.kleinanzeigen.de/s-preis::600/s-seite:2/c228?keywords=Gaming+PC&locationStr=Weilburg&radius=200`; category only gives `/s-seite:1/c228`.

**Done when**: offline tests pass (FR-002, FR-004, FR-006, FR-007 at the URL level).

### Step 3: Expose the parameter on both endpoints

- Add an optional integer `category_id` (≥ 1), declared once as an `Annotated` type in `routers/search_parameters.py`, to [routers/inserate_ultra.py](../../routers/inserate_ultra.py) and [routers/inserate_detailed_ultra.py](../../routers/inserate_detailed_ultra.py), and pass it through `ultra_optimized_scrape_inserate` → `ultra_optimized_scrape` → `build_search_url`.
- Log unexpected errors in both routers before answering with a 500, and in `/inserate-detailed` also for each listing whose details fail unexpectedly (constitution II). Responses stay the same.
- Tests (`tests/test_category_param.py`, offline), on **both** endpoints unless noted:
  - `category_id=228` reaches the scraper as `228`; leaving it out passes `None` (FR-001, FR-003, FR-011).
  - `abc`, `0` and `-5` return 422 naming `category_id` (FR-008).
  - `99999` is accepted and passed on like any other ID (FR-009).
  - On the scraper, with page fetching replaced by a stub that records URLs: `page=2, page_count=3` fetches pages 2 to 4, each with `/c228` and all other filters (FR-005). The same search without a category makes the same number of requests (SC-005).
  - An unexpected error is logged and answered with a 500.
  - `/inserate-detailed` only: an unexpected error for one listing is logged with its ID, and the other listings are still returned.
  - The generated OpenAPI documentation describes `category_id` (FR-012).

**Done when**: offline tests pass. The feature is now usable.

### Step 4: Check against the live site

- `tests/test_category_live.py`, marked `integration`, against a running API: quickstart checks 2 (all URLs `-228-`), 3 (all filters, two pages, prices ≤ 600, and a lower `total_results` than the same search without `max_price`), 6 (`99999` returns listings, no error), 8 (same on `/inserate-detailed`) and 10 (a top-level category includes its subcategories: `total_results` rises from PCs to Elektronik to no category).
- Run the full quickstart table by hand once, including the comparison with the website and a look at the response times (indication only), and record the counts in research.md.

**Done when**: integration tests and quickstart checks pass (FR-002, FR-004 to FR-006, FR-009, FR-011, SC-001, SC-002, SC-005).

### Step 5: Document

- README: `category_id` in the parameter list of `GET /inserate` (the list for `GET /inserate-detailed` refers to it); how to read the ID from a website URL; the Gaming PC / Weilburg example; a changelog entry for the new parameter. The entry also says that an unknown ID returns uncategorized results, because Kleinanzeigen drops it.

**Done when**: FR-012 and SC-004 are met; the branch is ready for a pull request to `develop`.

## Risks

| Risk | Mitigation |
|---|---|
| Kleinanzeigen changes its URL format and silently drops a filter. | The live tests check that filters change the result count, not only that results come back (R3). |
| A future change breaks searches without a category. | Step 1's exact URL tests. |
| A mistyped but well-formed category ID returns uncategorized results without a warning. | Intended (FR-009); the README says so. |
| The planned redesign of the search filters renames parameters. | `category_id` follows Kleinanzeigen's own field `categoryId`; the redesign can extend the shared URL builder. |

## Complexity Tracking

| Deviation | Why accepted | Simpler alternative rejected because |
|---|---|---|
| Changed functions stay over 40 lines (constitution II): `ultra_optimized_scrape` and the two endpoint functions. | The feature only passes one parameter through them. Step 1 already makes `ultra_optimized_scrape` shorter by moving the URL building out. | Splitting them fully would rewrite paging, metrics and detail fetching in a feature that must not change existing searches (FR-003). The constitution asks for a separate spec for such rewrites. |
