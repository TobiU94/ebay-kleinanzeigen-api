# Tasks: Sort Order and Offer Type for the Search Endpoints

**Input**: Design documents from `specs/005-sort-and-offer-type/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/search-endpoints.md](contracts/search-endpoints.md), [quickstart.md](quickstart.md)

**Tests**: Required. The constitution (principle I) demands test-first development and an offline test for every requirement.

**Organization**: Tasks are grouped by user story, in priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1, US2, US3)
- Paths are relative to the repository root. Run all commands in the devcontainer.
- A test task is done when the test fails for the reason given. Tests marked "passes at once" are the exception: they protect behaviour that already exists.

---

## Phase 1: Setup

**Purpose**: Confirm a clean starting point. No new dependencies are needed.

- [X] T001 Run `uv run pytest -q` and `uv run pre-commit run --all-files` with the configuration in `pyproject.toml` and `.pre-commit-config.yaml`; both must pass before any code changes. Run pre-commit in a clone inside the container, not in the mounted folder (`CLAUDE.md`, "Running things")

---

## Phase 2: Foundational

**Purpose**: Share the test helpers of the category tests, so the new tests don't copy them (constitution IV).

- [X] T002 Move the helpers out of `tests/test_category_param.py` without changing any test's behaviour: `ENDPOINTS`, `on_every_search_endpoint`, `CategoryDirectoryStub` and `_stub_search` (renamed `stub_search`) into a new module `tests/search_endpoints.py`, and the fixtures `directory` and `client` into `tests/conftest.py`. All existing tests pass

**Checkpoint**: All offline tests pass; no application code has changed.

---

## Phase 3: User Story 1 - See the newest listings first (Priority: P1) 🎯 MVP

**Goal**: Both search endpoints accept `sort` and return the newest listings first when asked.

**Independent Test**: `GET /inserate?query=golf&category_id=216&location=Weilburg&radius=50` gives a different order with `sort=newest`, descending by `published_at` apart from top listings (quickstart checks 1 and 2).

### Tests for User Story 1 (write first)

- [X] T003 [P] [US1] Add tests in `tests/test_search_url.py` for `build_search_url` with `sort`, with the expected URLs written out in full: `newest` alone and with all other filters including `category_id`; `recommended` and `None` give the URL without the option (FR-002, FR-004, FR-006). Fails: unknown argument
- [X] T004 [P] [US1] Create `tests/test_sort_and_offer_param.py` with the helpers from T002. On both endpoints: `newest` and `recommended` reach the scraper stub; without the option it gets `None`; the OpenAPI document lists `sort` as optional with exactly the allowed values and mentions top listings (FR-001, FR-006, FR-011). Fails: the parameter does not exist
- [X] T005 [US3] Add tests in `tests/test_sort_and_offer_param.py` on both endpoints: `cheapest`, `Newest` and an empty value for `sort` give 422; the error is located at `sort` and names both allowed values; the scraper stub isn't called (FR-007, SC-005). Fails: the unknown parameter is ignored and the search runs
- [X] T006 [US1] Add a test in `tests/test_sort_and_offer_param.py` that runs `ultra_optimized_scrape_inserate` with the `requested_urls` and `stub_browser_manager` fixtures, `sort="newest"`, all other filters, `page=2` and `page_count=3`: pages 2, 3 and 4 are requested, each with the option and all filters, and there are no other requests (FR-004, FR-005). Fails: unknown argument
- [X] T007 [US1] Add tests in `tests/test_sort_and_offer_param.py` that run the scraper with `sort="newest"` and a page stub returning several listings per page (FR-002, FR-004, FR-008). Fails: unknown argument. (a) Page 1 starts with an old top listing and page 2 repeats a listing of page 1: the page order is kept across both pages, the top listing stays first and marked with `is_top_ad`, and the repeated listing appears once. (b) The same pages with a `min_publish_date` that only the top listing is older than: both pages are requested and only the top listing is removed. (c) Page 1 has an older listing that isn't a top listing: only page 1 is requested, and that listing is removed
- [X] T008 [US1] Add a test in `tests/test_sort_and_offer_param.py` for `GET /inserate-detailed`: with stubbed details that finish in reverse order and fail for one listing, the others keep the order of the search (story 1, scenario 5). Passes at once

### Implementation for User Story 1

- [X] T009 [US1] In `utils/search_url.py`, define the type `SortOrder` with the allowed values from data-model.md (`Request parameters.sort`) as a `Literal` (research.md, R4), and Kleinanzeigen's parameter name and value as named constants. Add `sort: SortOrder | None = None` to `build_search_url` (data-model.md, "Search URL"). T003 passes
- [X] T010 [US1] Pass `sort` through `ultra_optimized_scrape_inserate` and `UltraOptimizedScraper.ultra_optimized_scrape` to `build_search_url` in `scrapers/inserate_ultra_optimized.py`. T006 and T007 pass
- [X] T011 [US1] Declare the shared query parameter for `sort` in `routers/search_parameters.py`, using `SortOrder` (data-model.md, `Request parameters.sort`) and a description based on contracts/search-endpoints.md
- [X] T012 [US1] Add `sort` to the endpoints in `routers/inserate_ultra.py` and `routers/inserate_detailed_ultra.py` and pass it to the scraper. T004 and T005 pass

### Live check for User Story 1

- [X] T013 [US1] Create `tests/test_sort_and_offer_live.py`, marked `integration`, following `tests/test_category_live.py` (server check, pause between requests). Leave out top listings in all comparisons. Check that the PC search from quickstart.md with `sort=newest&page_count=2` is in descending order of `published_at`; that "golf" in category 216 with `sort=newest` is too; and that for at least one search of a short list starting with "golf" the order differs from the default. Repeat a failed comparison once, because listings can change in between (SC-001). Run it against the API

**Checkpoint**: `sort` works on both endpoints and can be used on its own.

---

## Phase 4: User Story 2 - Leave out wanted ads (Priority: P1)

**Goal**: Both search endpoints accept `offer_type=offers` and then return no wanted ads.

**Independent Test**: The PC search has a lower `total_results` with `offer_type=offers`, equal to the website's (quickstart checks 3 to 6).

### Tests for User Story 2 (write first)

- [X] T014 [P] [US2] Add tests in `tests/test_search_url.py` for `build_search_url` with `offer_type`, with the expected URLs written out in full: alone; together with `sort="newest"` and all other filters (the example in contracts/search-endpoints.md); together with `sort="newest"` without `max_price`; `None` gives the URL without the option (FR-003, FR-004, FR-006). Fails: unknown argument
- [X] T015 [P] [US2] Add tests in `tests/test_sort_and_offer_param.py` on both endpoints: `offers` reaches the scraper stub; without the option it gets `None`; each option works without the other; the OpenAPI document lists `offer_type` as optional with its allowed value (FR-001, FR-003, FR-004, FR-011). Fails: the parameter does not exist
- [X] T016 [US3] Add tests in `tests/test_sort_and_offer_param.py` on both endpoints: `wanted`, `Offers` and an empty value for `offer_type` give 422; the error is located at `offer_type` and names the allowed value; the scraper stub isn't called (FR-007, SC-005). Fails: the unknown parameter is ignored and the search runs
- [X] T017 [US2] Extend the test from T006 in `tests/test_sort_and_offer_param.py` with a case for both options together: every requested page has both (FR-005). Fails: unknown argument
- [X] T018 [US2] Add a test in `tests/test_sort_and_offer_param.py` on both endpoints: with both options and category `99999`, the options reach the scraper and the response has the category warning; with a known category, it has the same fields as without the options (FR-009, FR-010). Fails: the option doesn't reach the scraper

### Implementation for User Story 2

- [X] T019 [US2] In `utils/search_url.py`, define the type `OfferType` with the allowed value from data-model.md (`Request parameters.offer_type`) as a `Literal`, and Kleinanzeigen's parameter name and value as named constants. Add `offer_type: OfferType | None = None` to `build_search_url` (data-model.md, "Search URL"). T014 passes
- [X] T020 [US2] Pass `offer_type` through `ultra_optimized_scrape_inserate` and `UltraOptimizedScraper.ultra_optimized_scrape` to `build_search_url` in `scrapers/inserate_ultra_optimized.py`. T017 passes
- [X] T021 [US2] Declare the shared query parameter for `offer_type` in `routers/search_parameters.py`, using `OfferType` (data-model.md, `Request parameters.offer_type`), and add it to the endpoints in `routers/inserate_ultra.py` and `routers/inserate_detailed_ultra.py`. T015, T016 and T018 pass

### Live check for User Story 2

- [X] T022 [US2] Add checks in `tests/test_sort_and_offer_live.py` (URLs in quickstart.md, section 3). Repeat a failed comparison once. Run them against the API
  - `total_results` of the PC search is lower with `offer_type=offers` and equals that of the website's offers URL, read through `POST /inserate-by-url` (SC-002)
  - Read wanted ads from the website's wanted-ads URL through `POST /inserate-by-url`. Search for the exact title of one in category 228: without the option the ad is in the results, with it the ad is gone. If the search without the option doesn't return the ad, try the next one, at most five; if none is found, the test fails with that reason (SC-003)
  - Category `99999` with both options gives the warning (SC-004)
- [X] T023 [US2] Add one check in `tests/test_sort_and_offer_live.py` for `GET /inserate-detailed`: the PC search with both options returns its listings (under `data`) in descending order of `published_at` apart from top listings, and its `total_results` is lower than that of `GET /inserate` without the options (FR-001). Run it against the API

**Checkpoint**: Both options work, alone and together. This is all DealHunter needs.

---

## Phase 5: User Story 3 - Learn about a wrong value right away (Priority: P2)

**Goal**: An unsupported value is rejected with the allowed values, before anything is requested from Kleinanzeigen.

**Independent Test**: `sort=cheapest` and `offer_type=wanted` give 422 with the allowed values (quickstart check 7).

This phase has no tasks of its own. The `Literal` types from T009 and T019 reject wrong values as soon as the parameters exist, so the tests have to come before them (constitution I). They are T005 in Phase 3 and T016 in Phase 4.

**Checkpoint**: T005 and T016 pass; all stories are complete.

---

## Phase 6: Polish

- [X] T024 [P] Update `README.md`: `sort` and `offer_type` in the parameter list of `GET /inserate` (the list for `GET /inserate-detailed` refers to it), with allowed values, the behaviour without them, and that top listings may come first and be older; an example with both; the recommendation to use `sort=newest` with `min_publish_date`; a changelog entry for v0.4.0 (FR-011)
- [X] T025 [P] Update the code map in `CLAUDE.md`: `routers/search_parameters.py` now declares `category_id`, `sort` and `offer_type`
- [X] T026 Go through `specs/005-sort-and-offer-type/quickstart.md` once by hand, including the comparison with the website, and record date, URLs and results in `specs/005-sort-and-offer-type/research.md` as R8
- [X] T027 Run `uv run pytest -q` in the devcontainer and `uv run pre-commit run --all-files` in a clone that has the changes, as in T001. Check that no test in `tests/test_search_url.py` that existed before this feature was changed (FR-006, SC-006)

## Phase 7: Addition after trying it out

- [X] T028 [US2] Add `wanted` to `offer_type` (data-model.md, `Request parameters.offer_type`), tests first: `utils/search_url.py`, `routers/search_parameters.py`, `README.md`, and a live comparison with the website's wanted-ads total in `tests/test_sort_and_offer_live.py`. Check in the API docs that both options are dropdowns with an empty entry that sends nothing

---

## Dependencies

```text
T001 ─► T002 ─► US1 (T003–T013) ─► US2 (T014–T023) ─► T024, T025 ─► T026 ─► T027 ─► T028
```

- **US1 and US2** don't need each other to work, but change the same files, so they are done one after the other. T017 also extends a test of US1.
- **US3** has its tests in the phases of the other two stories: T005 before T009, T016 before T019.
- Within a story: tests, then the URL builder, the scraper, the endpoints, and the live check.

## Parallel Opportunities

- US1: T003 and T004 (different test files)
- US2: T014 and T015 (different test files)
- Polish: T024 and T025

The feature is small and mostly touches the same few files, so working through it in order is simplest.

## Implementation Strategy

1. **MVP**: Phases 1 to 3. `sort=newest` can be used.
2. **Complete for DealHunter**: Phase 4. Both options work.
3. **Finish**: Phase 6, then a pull request to `develop`.

Release v0.4.0 and the switch in DealHunter come afterwards and are not part of these tasks (plan.md, "Afterwards").
