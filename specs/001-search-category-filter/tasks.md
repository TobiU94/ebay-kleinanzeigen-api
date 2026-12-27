# Tasks: Category Filter for Search Requests

**Input**: Design documents from `specs/001-search-category-filter/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/search-endpoints.md](contracts/search-endpoints.md), [quickstart.md](quickstart.md)

**Tests**: Required. The constitution (principle I) demands test-first development and an offline test for every requirement.

**Organization**: Tasks are grouped by user story. User Story 3 is deferred (spec, Clarifications 2026-12-27), so it has no tasks.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1, US2, US4)
- Paths are relative to the repository root. Run all commands in the devcontainer.
- A test task is done when the test fails for the reason given. Tasks marked "passes at once" are the exception: they protect behaviour that already exists.

---

## Phase 1: Setup

**Purpose**: Confirm a clean starting point. No new dependencies or project structure are needed.

- [ ] T001 Run `uv run pytest -q` and `uv run pre-commit run --all-files` with the configuration in `pyproject.toml` and `.pre-commit-config.yaml`; both must pass before any code changes. Run pre-commit in a fresh clone, not in the mounted folder (`git clone /workspaces/ebay-kleinanzeigen-api <temporary folder>`): on a Windows drive Ruff reports EXE002 for every file (`CLAUDE.md`).

---

## Phase 2: Foundational (plan step 1)

**Purpose**: Move the URL building into its own function without changing any URL. All stories build on it.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T002 Write a test in `tests/test_search_url.py` that pins the URLs the scraper requests today: call `UltraOptimizedScraper.ultra_optimized_scrape` with `ultra_optimized_fetch_page` replaced by a stub that records each URL and returns one listing, a successful `PageMetrics` and no extras. The scraper also needs a stub browser manager with `_semaphore` (an `asyncio.Semaphore`, read when the scraper is created) and `get_performance_metrics()` returning `contexts_in_use` and `contexts_in_pool` as numbers; no real browser is started. Put both stubs in a new `tests/conftest.py` as fixtures, because T009 uses them too. Cover: nothing set; query only; query with umlauts and `&`; min price only; max price only; all filters; `page=2, page_count=3`. Write the expected URLs out in full. Passes at once (FR-003)
- [ ] T003 Add tests in `tests/test_search_url.py` that call `build_search_url(query, location, radius, min_price, max_price, page)` from `utils/search_url.py` directly and expect the same URLs as T002. Fails: the module does not exist
- [ ] T004 Create `build_search_url` with type hints in `utils/search_url.py`, with the base URL as a named constant, by moving the logic from the block `# Build URLs efficiently` in `scrapers/inserate_ultra_optimized.py`. URL shapes: data-model.md, "Search URL", column "Without `category_id`"
- [ ] T005 Replace that block in `scrapers/inserate_ultra_optimized.py` with one `build_search_url` call per page inside `create_page_task`; give `create_page_task` a return type hint (constitution II); remove imports that are no longer used. T002 and T003 pass

**Checkpoint**: All offline tests pass and every URL is the same as before.

---

## Phase 3: User Story 1 - Search within one category (Priority: P1) 🎯 MVP

**Goal**: `GET /inserate` accepts `category_id` and returns only listings from that category.

**Independent Test**: `GET /inserate?query=Gaming%20PC&category_id=228` returns only listings whose URL ends in `-228-<number>`; without `category_id` the results are as before (quickstart checks 1, 2, 5, 6, 7).

### Tests for User Story 1 (write first, must fail)

- [ ] T006 [P] [US1] Add tests in `tests/test_search_url.py`: `build_search_url` with `category_id=228` appends `/c228` after the page segment, with a query and with the category alone (`/s-seite:1/c228`); `category_id=99999` is appended the same way (FR-002, FR-007, FR-009). Fails: unknown argument
- [ ] T007 [P] [US1] Create `tests/test_category_param.py` with a `TestClient` app and a scraper stub that records its arguments (pattern: `tests/test_response_schema.py`). On `GET /inserate`: `228` and `99999` arrive as integers; leaving `category_id` out passes `None`; `abc`, `0` and `-5` return 422 with an error located at `category_id` (FR-001, FR-003, FR-008, FR-009). Fails: the parameter does not exist
- [ ] T008 [US1] Add a test in `tests/test_category_param.py`: when the scraper raises an unexpected error, `GET /inserate` logs it and answers 500 (constitution II). Fails: nothing is logged
- [ ] T009 [US1] Add a test in `tests/test_category_param.py` that runs the scraper with the stubs from T002 (`tests/conftest.py`), `category_id=228`, all other filters, `page=2` and `page_count=3`: pages 2, 3 and 4 are requested, each URL with `/c228` and all filters (FR-005); the same search without a category makes the same number of requests (SC-005). Fails: unknown argument
- [ ] T010 [US1] Add a test in `tests/test_category_param.py` that the generated OpenAPI document describes `category_id` on `GET /inserate`, including where to find the ID (FR-012). Fails: the parameter does not exist

### Implementation for User Story 1

- [ ] T011 [US1] Add `category_id: int | None = None` to `build_search_url` in `utils/search_url.py` and append `/c{category_id}` when it is set (data-model.md, "Search URL", column "With `category_id`"). T006 passes
- [ ] T012 [US1] Pass `category_id` through `ultra_optimized_scrape_inserate` and `UltraOptimizedScraper.ultra_optimized_scrape` to `build_search_url` in `scrapers/inserate_ultra_optimized.py`. T009 passes
- [ ] T013 [US1] Create `routers/search_parameters.py` with one reusable `Annotated` type for `category_id`, validated as defined in data-model.md, `Search request.category_id`, with a description that says where to find the ID. Use it for the new `category_id` query parameter in `routers/inserate_ultra.py` and pass the value to the scraper. Add the missing return type hint to the endpoint function (constitution II). T007 and T010 pass
- [ ] T014 [US1] Log unexpected errors with their traceback before the 500 response in `routers/inserate_ultra.py`. T008 passes

**Checkpoint**: The category filter works on `GET /inserate`. This is the MVP.

---

## Phase 4: User Story 2 - Combine category with location, radius and price (Priority: P1)

**Goal**: The category applies together with all other filters, on every page.

**Independent Test**: The Gaming PC / Weilburg search (quickstart checks 3 and 4) returns only listings in category 228 at or under 600 €, and its `total_results` drops when a price limit is added.

The shared URL builder from Phases 2 and 3 already combines the filters, and T009 already covers several pages, so this test should pass at once. If it fails, fix `utils/search_url.py` or `scrapers/inserate_ultra_optimized.py` before moving on.

- [ ] T015 [US2] Add tests in `tests/test_search_url.py` for `category_id` with every other filter: the exact page 2 URL in contracts/search-endpoints.md ("Example"), min price only, and location with radius but no query (FR-004, FR-006)

**Checkpoint**: Combined filters are protected by offline tests for every page.

---

## Phase 5: User Story 4 - Same filter on the detailed search (Priority: P3)

**Goal**: `GET /inserate-detailed` handles `category_id` exactly like `GET /inserate`.

**Independent Test**: Quickstart check 8: the same category search on both endpoints returns only listings from that category, and invalid values give the same 422.

### Tests for User Story 4 (write first, must fail)

- [ ] T016 [US4] Parametrize the tests from T007, T008 and T010 in `tests/test_category_param.py` over both endpoints (FR-011, FR-012). Add a test for `/inserate-detailed` only: when fetching the details of one of two listings raises an unexpected error, the error is logged with the listing's ID, and the response still has the other listing with `listings_found` 2 and `details_fetched` 1 (constitution II). Fails for `/inserate-detailed`: no parameter, nothing logged

### Implementation for User Story 4

- [ ] T017 [US4] Add the `category_id` query parameter to `routers/inserate_detailed_ultra.py`, validated as defined in data-model.md, `Search request.category_id`, by importing the type created in T013 from `routers/search_parameters.py` (constitution IV), pass it to the scraper, and log unexpected errors with their traceback: before the 500 response, and per listing (with its ID) in `fetch_single_detail`. Complete the type hints of the endpoint function, `fetch_single_detail` and `fetch_with_semaphore` (constitution II). The response does not change. T016 passes

**Checkpoint**: Both live search endpoints behave the same.

---

## Phase 6: Polish and live checks (plan steps 4 and 5)

- [ ] T018 [P] Create `tests/test_category_live.py`, marked `integration`, covering quickstart checks 2, 3, 6, 8 and 10, including that `total_results` is lower with `max_price` than without, and that it rises from PCs (`228`) to Elektronik (`161`) to no category. Space out the requests as `tests/test_inserate_by_url_live.py` does
- [ ] T019 Start the API and run `uv run pytest -q -m integration tests/test_category_live.py`; all tests must pass
- [ ] T020 Go through the quickstart table and the website comparison in `specs/001-search-category-filter/quickstart.md` by hand and record date, URLs, counts and response times (indication only) in `specs/001-search-category-filter/research.md` (SC-001, SC-002, constitution VII)
- [ ] T021 [P] Update `README.md`: `category_id` in the `GET /inserate` parameter list; how to read the ID from a website URL; the Gaming PC / Weilburg example; a changelog entry that also says an unknown ID returns uncategorized results (FR-012, SC-004)
- [ ] T022 Run `uv run pytest -q` and `uv run pre-commit run --all-files` as configured in `pyproject.toml` and `.pre-commit-config.yaml`; both must pass. Run pre-commit in a fresh clone, not in the mounted folder (`git clone /workspaces/ebay-kleinanzeigen-api <temporary folder>`): on a Windows drive Ruff reports EXE002 for every file (`CLAUDE.md`). The clone only holds committed changes, so commit first

---

## Dependencies & Execution Order

```text
Setup (T001) ─► Foundational (T002–T005) ─► US1 (T006–T014) ─┬─► US2 (T015) ──────┬─► Polish (T018–T022)
                                                             └─► US4 (T016–T017) ─┘
```

- **US1** needs the URL builder from Phase 2.
- **US2** and **US4** need US1, but not each other.
- **Within a story**: tests come before the code that makes them pass. T012 needs T011; T013 needs T012.
- **Polish**: T019 needs T018; T020 needs T019 to pass; T022 comes last.

### Parallel opportunities

- **US1**: T006 and T007 (different test files)
- **US2 and US4**: T015 and T016 (different test files)
- **Polish**: T018 and T021 (different files)

---

## Implementation Strategy

1. **MVP**: Phases 1 to 3. `GET /inserate` can filter by category; review here.
2. **Safeguard**: Phase 4 protects the filter combinations.
3. **Complete**: Phase 5 brings the detailed search in line.
4. **Ship**: Phase 6 checks the live site and updates the README. Then open a pull request to `develop`.

Commit after each phase at the latest, with a test no later than the code it covers (constitution I). Suggested types: `refactor:` for Phase 2, `feat:` for Phases 3 and 5, `test:` for Phase 4, `docs:` for T021.
