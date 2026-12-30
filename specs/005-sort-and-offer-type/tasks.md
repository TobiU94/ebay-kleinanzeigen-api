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

- [ ] T001 Run `uv run pytest -q` and `uv run pre-commit run --all-files` with the configuration in `pyproject.toml` and `.pre-commit-config.yaml`; both must pass before any code changes. Run pre-commit in a clone inside the container, not in the mounted folder (`CLAUDE.md`, "Running things")

---

## Phase 2: Foundational

**Purpose**: Share the test helpers of the category tests, so the new tests don't copy them (constitution IV).

- [ ] T002 Move the helpers out of `tests/test_category_param.py` without changing any test's behaviour: `ENDPOINTS`, `on_every_search_endpoint`, `CategoryDirectoryStub` and `_stub_search` (renamed `stub_search`) into a new module `tests/search_endpoints.py`, and the fixtures `directory` and `client` into `tests/conftest.py`. All existing tests pass

**Checkpoint**: All offline tests pass; no application code has changed.

---

## Phase 3: User Story 1 - See the newest listings first (Priority: P1) 🎯 MVP

**Goal**: Both search endpoints accept `sort` and return the newest listings first when asked.

**Independent Test**: `GET /inserate?query=golf&category_id=216&location=Weilburg&radius=50` gives a different order with `sort=newest`, descending by `published_at` apart from top listings (quickstart checks 1 and 2).

### Tests for User Story 1 (write first)

- [ ] T003 [P] [US1] Add tests in `tests/test_search_url.py` for `build_search_url` with `sort`, with the expected URLs written out in full: `newest` alone and with all other filters including `category_id`; `recommended` and `None` give the URL without the option (FR-002, FR-004, FR-006). Fails: unknown argument
- [ ] T004 [P] [US1] Create `tests/test_sort_and_offer_param.py` with the helpers from T002. On both endpoints: `newest` and `recommended` reach the scraper stub; without the option it gets `None`; the OpenAPI document lists `sort` as optional with exactly the allowed values and mentions top listings (FR-001, FR-006, FR-011). Fails: the parameter does not exist
- [ ] T005 [US1] Add a test in `tests/test_sort_and_offer_param.py` that runs `ultra_optimized_scrape_inserate` with the `requested_urls` and `stub_browser_manager` fixtures, `sort="newest"`, all other filters, `page=2` and `page_count=3`: pages 2, 3 and 4 are requested, each with the option and all filters, and there are no other requests (FR-004, FR-005). Fails: unknown argument
- [ ] T006 [US1] Add a test in `tests/test_sort_and_offer_param.py` that runs the scraper with `sort="newest"` and a page stub returning several listings per page, with an old top listing first and one listing repeated on page 2: the result keeps the page order across both pages, the top listing stays first and marked with `is_top_ad`, and the repeated listing appears once. Run it again with `min_publish_date`: paging stops at the first page with an older listing that isn't a top listing (FR-002, FR-004, FR-008). Fails: unknown argument
- [ ] T007 [US1] Add a test in `tests/test_sort_and_offer_param.py` for `GET /inserate-detailed`: with stubbed details that finish in reverse order and fail for one listing, the others keep the order of the search (story 1, scenario 5). Passes at once

### Implementation for User Story 1

- [ ] T008 [US1] In `utils/search_url.py`, define the type `SortOrder` with the allowed values from data-model.md (`Request parameters.sort`) as a `Literal` (research.md, R4), and Kleinanzeigen's parameter name and value as named constants. Add `sort: SortOrder | None = None` to `build_search_url` (data-model.md, "Search URL"). T003 passes
- [ ] T009 [US1] Pass `sort` through `ultra_optimized_scrape_inserate` and `UltraOptimizedScraper.ultra_optimized_scrape` to `build_search_url` in `scrapers/inserate_ultra_optimized.py`. T005 and T006 pass
- [ ] T010 [US1] Declare the shared query parameter for `sort` in `routers/search_parameters.py`, using `SortOrder` (data-model.md, `Request parameters.sort`) and a description based on contracts/search-endpoints.md
- [ ] T011 [US1] Add `sort` to the endpoints in `routers/inserate_ultra.py` and `routers/inserate_detailed_ultra.py` and pass it to the scraper. T004 passes

### Live check for User Story 1

- [ ] T012 [US1] Create `tests/test_sort_and_offer_live.py`, marked `integration`, following `tests/test_category_live.py` (server check, pause between requests). Leave out top listings in all comparisons. Check that the PC search from quickstart.md with `sort=newest&page_count=2` is in descending order of `published_at`; that "golf" in category 216 with `sort=newest` is too; and that for at least one search of a short list starting with "golf" the order differs from the default. Repeat a failed comparison once, because listings can change in between (SC-001). Run it against the API

**Checkpoint**: `sort` works on both endpoints and can be used on its own.

---

## Phase 4: User Story 2 - Leave out wanted ads (Priority: P1)

**Goal**: Both search endpoints accept `offer_type=offers` and then return no wanted ads.

**Independent Test**: The PC search has a lower `total_results` with `offer_type=offers`, equal to the website's (quickstart checks 3 to 6).

### Tests for User Story 2 (write first)

- [ ] T013 [P] [US2] Add tests in `tests/test_search_url.py` for `build_search_url` with `offer_type`, with the expected URLs written out in full: alone; together with `sort="newest"` and all other filters (the example in contracts/search-endpoints.md); together with `sort="newest"` without `max_price`; `None` gives the URL without the option (FR-003, FR-004, FR-006). Fails: unknown argument
- [ ] T014 [P] [US2] Add tests in `tests/test_sort_and_offer_param.py` on both endpoints: `offers` reaches the scraper stub; without the option it gets `None`; each option works without the other; the OpenAPI document lists `offer_type` as optional with its allowed value (FR-001, FR-003, FR-004, FR-011). Fails: the parameter does not exist
- [ ] T015 [US2] Extend the test from T005 in `tests/test_sort_and_offer_param.py` with a case for both options together: every requested page has both (FR-005). Fails: unknown argument
- [ ] T016 [US2] Add a test in `tests/test_sort_and_offer_param.py` on both endpoints: with both options and category `99999`, the options reach the scraper and the response has the category warning; with a known category, it has the same fields as without the options (FR-009, FR-010). Fails: the option doesn't reach the scraper

### Implementation for User Story 2

- [ ] T017 [US2] In `utils/search_url.py`, define the type `OfferType` with the allowed value from data-model.md (`Request parameters.offer_type`) as a `Literal`, and Kleinanzeigen's parameter name and value as named constants. Add `offer_type: OfferType | None = None` to `build_search_url` (data-model.md, "Search URL"). T013 passes
- [ ] T018 [US2] Pass `offer_type` through `ultra_optimized_scrape_inserate` and `UltraOptimizedScraper.ultra_optimized_scrape` to `build_search_url` in `scrapers/inserate_ultra_optimized.py`. T015 passes
- [ ] T019 [US2] Declare the shared query parameter for `offer_type` in `routers/search_parameters.py`, using `OfferType` (data-model.md, `Request parameters.offer_type`), and add it to the endpoints in `routers/inserate_ultra.py` and `routers/inserate_detailed_ultra.py`. T014 and T016 pass

### Live check for User Story 2

- [ ] T020 [US2] Add checks in `tests/test_sort_and_offer_live.py`: `total_results` of the PC search is lower with `offer_type=offers` and equals that of the website's offers URL, read through `POST /inserate-by-url`; a listing from the website's wanted-ads URL that a search returns without the option is missing with it; category `99999` with both options gives the warning (SC-002, SC-003, SC-004; URLs in quickstart.md, section 3). Repeat a failed comparison once. Run it against the API

**Checkpoint**: Both options work, alone and together. This is all DealHunter needs.

---

## Phase 5: User Story 3 - Learn about a wrong value right away (Priority: P2)

**Goal**: An unsupported value is rejected with the allowed values, before anything is requested from Kleinanzeigen.

**Independent Test**: `sort=cheapest` and `offer_type=wanted` give 422 with the allowed values (quickstart check 7).

The `Literal` types from T008 and T017 already do this, so no implementation task is needed.

- [ ] T021 [US3] Add tests in `tests/test_sort_and_offer_param.py` on both endpoints: `cheapest`, `Newest` and an empty value for `sort`, and `wanted`, `Offers` and an empty value for `offer_type`, give 422; the error is located at the parameter and names every allowed value; the scraper stub isn't called (FR-007, SC-005). Passes at once. Prove that the test can fail: change each type in `utils/search_url.py` to `str` for one run, then change it back

**Checkpoint**: All stories are complete.

---

## Phase 6: Polish

- [ ] T022 [P] Update `README.md`: `sort` and `offer_type` in the parameter list of `GET /inserate` (the list for `GET /inserate-detailed` refers to it), with allowed values, the behaviour without them, and that top listings may come first and be older; an example with both; the recommendation to use `sort=newest` with `min_publish_date`; a changelog entry for v0.4.0 (FR-011)
- [ ] T023 [P] Update the code map in `CLAUDE.md`: `routers/search_parameters.py` now declares `category_id`, `sort` and `offer_type`
- [ ] T024 Go through `specs/005-sort-and-offer-type/quickstart.md` once by hand, including the comparison with the website, and record date, URLs and results in `specs/005-sort-and-offer-type/research.md` as R6
- [ ] T025 Run `uv run pytest -q` in the devcontainer and `uv run pre-commit run --all-files` in a clone that has the changes, as in T001. Check that no test in `tests/test_search_url.py` that existed before this feature was changed (FR-006, SC-006)

---

## Dependencies

```text
T001 ─► T002 ─► US1 (T003–T012) ─► US2 (T013–T020) ─► US3 (T021) ─► T022, T023 ─► T024 ─► T025
```

- **US1 and US2** don't need each other to work, but change the same files, so they are done one after the other. T015 also extends a test of US1.
- **US3** checks both options and needs T011 and T019.
- Within a story: tests, then the URL builder, the scraper, the endpoints, and the live check.

## Parallel Opportunities

- US1: T003 and T004 (different test files)
- US2: T013 and T014 (different test files)
- Polish: T022 and T023

The feature is small and mostly touches the same few files, so working through it in order is simplest.

## Implementation Strategy

1. **MVP**: Phases 1 to 3. `sort=newest` can be used.
2. **Complete for DealHunter**: Phase 4. Both options work.
3. **Finish**: Phases 5 and 6, then a pull request to `develop`.

Release v0.4.0 and the switch in DealHunter come afterwards and are not part of these tasks (plan.md, "Afterwards").
