# Implementation Plan: Category Filter for Search Requests

**Branch**: `feature/001-search-category-filter` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-search-category-filter/spec.md`

## Summary

Add an optional `category_id` parameter to `GET /inserate` and `GET /inserate-detailed`. When it's set, the API appends `/c{category_id}` to the Kleinanzeigen search URL it already builds; nothing else in the URL changes. Live research showed this one segment is enough: Kleinanzeigen then applies the category together with the search term, location, radius, price and paging, with exactly the same result counts as its own search form ([research.md](research.md), R1–R3). Unknown IDs need no handling, because Kleinanzeigen redirects to the uncategorized search, which is the behaviour the spec asks for (R4). `POST /convert-url` starts reporting `category_id` as a supported parameter.

## Technical Context

**Language/Version**: Python ≥ 3.14 (`pyproject.toml`)

**Primary Dependencies**: FastAPI (request parameters and validation), Playwright/Chromium (page fetching, follows redirects)

**Storage**: N/A

**Testing**: pytest with `pytest-asyncio`; tests marked `integration` need a running API and are skipped by default (`addopts = -m "not integration"`). CI runs `uv run pytest -q`.

**Target Platform**: Linux container (Docker image, GitHub Actions). Development and local test runs use the devcontainer (`.devcontainer/`); native Windows can't install the dependencies (`uvloop`).

**Project Type**: Web service (scraping REST API)

**Performance Goals**: A category search makes the same number of Kleinanzeigen requests as the same search without a category (SC-005: within 10 % of the time).

**Constraints**: Searches without `category_id` must produce byte-identical Kleinanzeigen URLs to today's (FR-003).

**Scale/Scope**: 2 endpoints + 1 conversion endpoint; about 5 source files touched; no new dependencies.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against constitution v1.1.0.

| Principle | Status | How the plan meets it |
|---|---|---|
| I. Test-First | Pass | Every step starts with failing tests: URL-builder tests (Steps 1–2), parameter tests (Step 3) and `/convert-url` tests (Step 4) are offline; live checks are marked `integration` (Step 5) and never the only test for a behaviour. Each FR maps to a named test in the quickstart table. |
| II. Clean Code | Pass | New code is one small, typed, pure function plus one parameter per endpoint and one schema field. |
| III. SOLID | Pass | URL building moves out of the page-fetching loop into its own unit (`utils/search_url.py`); routers only declare and pass parameters; offline router tests swap the scraper for a stub. |
| IV. DRY | Pass | Both live endpoints use the one shared URL builder. |
| V. YAGNI | Pass | One optional parameter, no name lookup, no category list, no new dependencies. |
| VI. Devcontainer | Pass, once `feature/devcontainer` is merged | All test commands run in the devcontainer. Until that branch is in `develop`, this feature can't be validated the way the constitution requires, so it must be merged first. |
| VII. Faithful to Kleinanzeigen | Pass | Behaviour mirrors the website, including unknown categories (R4). Live checks are recorded in research.md; the live tests check that filters change the result count (R3). |
| VIII. GitFlow | Pass | Work is on `feature/001-search-category-filter`, branched from `develop`, merged back by pull request. |

**Post-design re-check**: pass. No new dependencies, projects or patterns; nothing to record under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-search-category-filter/
├── spec.md
├── plan.md              # this file
├── research.md          # live findings R1–R7
├── data-model.md        # request field and URL shapes
├── quickstart.md        # how to validate
├── contracts/
│   └── search-endpoints.md
├── checklists/
│   └── requirements.md
└── tasks.md             # next step: /speckit-tasks
```

### Source Code (repository root)

```text
utils/
├── search_url.py                  # NEW: build_search_url(); pure function, no browser
└── parse_kleinanzeigen_url.py     # map category_id into inserate_params (used by /convert-url)
scrapers/
└── inserate_ultra_optimized.py    # use build_search_url(); pass category_id through
routers/
├── inserate_ultra.py              # GET /inserate: new category_id parameter
└── inserate_detailed_ultra.py     # GET /inserate-detailed: new category_id parameter
schemas.py                         # InserateParams gains category_id; UnmappedParams loses it
tests/
├── test_search_url.py             # NEW: URL builder, offline
├── test_category_param.py         # NEW: parameter validation and pass-through, offline
├── test_convert_url.py            # update two tests, add one
└── test_category_live.py          # NEW: live checks, marked integration
README.md                          # parameter docs, example, changelog
```

**Structure Decision**: Keep the existing single-project layout. The only new module is `utils/search_url.py`, so the URL logic both endpoints share lives in one place and can be tested without a browser.

## Trajectory

Each step ends in a working, tested state, so the work can stop or be reviewed after any of them. Within each step the tests are written first and must fail before the code is changed (constitution I).

### Step 1: Extract the URL builder (no behaviour change)

- Add `build_search_url(query, location, radius, min_price, max_price, page, category_id=None) -> str` in `utils/search_url.py`, taking over the logic now inline in `UltraOptimizedScraper.ultra_optimized_scrape` (the block starting at the comment `# Build URLs efficiently`, [scrapers/inserate_ultra_optimized.py:590-615](../../scrapers/inserate_ultra_optimized.py#L590-L615)).
- Switch the scraper to call it once per page. Pages run from the request's `page` parameter to `page + page_count - 1`; the builder only ever receives the concrete page number.
- Tests (`tests/test_search_url.py`): without `category_id`, the output equals today's URLs exactly for: nothing set; query only; all filters; min price only; max price only; page 1 and page 3.

**Done when**: `pytest -q` passes and no live behaviour has changed. This guards FR-003 before anything new is added.

### Step 2: Add the category segment

- `build_search_url` appends `/c{category_id}` after the page segment when `category_id` is set (data-model.md, "Search URL").
- Tests: the research URLs are reproduced exactly, e.g. `query="Gaming PC", location="Weilburg", radius=200, max_price=600, page=2, category_id=228` gives `https://www.kleinanzeigen.de/s-preis::600/s-seite:2/c228?keywords=Gaming+PC&locationStr=Weilburg&radius=200`; category only gives `/s-seite:1/c228`.

**Done when**: unit tests pass (FR-002, FR-004, FR-005 at the URL level).

### Step 3: Expose the parameter on both endpoints

- Add `category_id: Optional[int] = Query(None, ge=1, description=…)` to [routers/inserate_ultra.py](../../routers/inserate_ultra.py) and [routers/inserate_detailed_ultra.py](../../routers/inserate_detailed_ultra.py), and pass it through `ultra_optimized_scrape_inserate` → `ultra_optimized_scrape` → `build_search_url`.
- Tests (`tests/test_category_param.py`, offline): replace the scraper with a stub that records its arguments, then check on **both** endpoints that `category_id=228` arrives as `228`; that omitting it passes `None`; and that `abc`, `0` and `-5` return 422 naming `category_id`.

**Done when**: offline tests pass (FR-001, FR-008, FR-011).

### Step 4: Make `/convert-url` report the category

- **Prerequisite**: feature [002](../002-convert-url-website-urls/spec.md) is merged; it makes `/convert-url` read website URLs correctly, including a category ID that shares the code part with a location (`k0c228l14447r200`). This step needs `/speckit-plan` to be re-run against it.
- In [utils/parse_kleinanzeigen_url.py](../../utils/parse_kleinanzeigen_url.py), add `category_id` to `_MAPPED_SOURCE_KEYS` and copy it into `inserate_params`.
- In [schemas.py](../../schemas.py), add `category_id: int | None` to `InserateParams` and remove it from `UnmappedParams`. Without the schema change FastAPI's response model silently drops the field.
- Update `test_category_only` and `test_category_keys_not_in_inserate_params` in [tests/test_convert_url.py](../../tests/test_convert_url.py) (they currently expect `category_id` under `unmapped`). Add a test for the contract example.

**Done when**: offline tests pass (FR-010).

### Step 5: Live verification

- `tests/test_category_live.py`, marked `integration`, against a running API: quickstart checks 2 (all URLs `-228-`), 3 (all filters, two pages, prices ≤ 600, and a lower `total_results` than the same search without `max_price`), and 6 (`99999` returns listings, no error).
- Run the full quickstart table by hand once.

**Done when**: integration tests and quickstart checks pass (FR-002, FR-004, FR-006, FR-009, SC-001, SC-002).

### Step 6: Documentation

- README: `category_id` in the parameter lists of both endpoints; how to find an ID with `/convert-url`; the Gaming PC / Weilburg example; a changelog entry noting that `/convert-url` now reports `category_id` under `inserate_params`.

**Done when**: FR-012 met.

## Risks

| Risk | Mitigation |
|---|---|
| Kleinanzeigen changes its URL format and silently drops a filter. | The live tests check that filters change the result count, not only that results come back (R3). |
| A future change breaks searches without a category. | Step 1's byte-for-byte URL tests. |
| `/convert-url` consumers read `unmapped.category_id`. | Changelog entry; the value is still in the response, just under `inserate_params`. |

## Complexity Tracking

No constitution violations to justify.
