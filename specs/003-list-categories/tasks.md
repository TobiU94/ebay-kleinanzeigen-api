# Tasks: List Categories

**Input**: Design documents from `specs/003-list-categories/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/categories-endpoint.md](contracts/categories-endpoint.md), [contracts/search-warning.md](contracts/search-warning.md), [quickstart.md](quickstart.md)

**Tests**: Required. The constitution (principle I) demands test-first development and an offline test for every requirement.

**Organization**: Tasks are grouped by user story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1 to US4)
- Paths are relative to the repository root. Run all commands in the devcontainer.
- A test task is done when the test fails for the reason given. Tasks marked "passes at once" are the exception: they protect behaviour that already exists.
- New functions have type hints; URLs, selectors and limits are named constants (constitution II).

## Shared names

Several tasks use these, so they are fixed here.

| Name | File | Purpose |
|---|---|---|
| `Category` | `utils/category_list.py` | one category |
| `OverviewEntry(link, name)` | `utils/category_list.py` | link and text of one entry as read from the page; either can be `None` |
| `OverviewGroup(top, subcategories)` | `utils/category_list.py` | a top-level entry and its subcategory entries |
| `build_categories(groups) -> list[Category]` | `utils/category_list.py` | builds parents and paths, rejects incomplete lists |
| `CategoryListUnavailable` | `utils/category_list.py` | exception; its text is only the reason, without the prefix the endpoint adds |
| `extract_overview(page) -> list[OverviewGroup]` | `scrapers/category_overview.py` | takes the entries from a loaded page |
| `read_category_overview(browser_manager) -> list[Category]` | `scrapers/category_overview.py` | loads the live page and returns its categories |
| `CategoryList(read_at, categories)` | `utils/category_directory.py` | the list with the time it was read |
| `CategoryDirectory(read, now)` with `async get() -> CategoryList` | `utils/category_directory.py` | keeps the list; `read` returns the categories, `now` the current UTC time |
| `app.state.category_directory` | `main.py` | the one directory of the running API |
| `unknown_category_warning(directory, category_id) -> str \| None` | `routers/category_check.py` | the warning, or nothing |

---

## Phase 1: Setup

- [X] T001 Run `uv run pytest -q` and `uv run pre-commit run --all-files` with the configuration in `pyproject.toml` and `.pre-commit-config.yaml`; both must pass before any code changes. Run pre-commit in a fresh clone in a temporary folder, not in the mounted folder (`CLAUDE.md`, "Running things")

---

## Phase 2: Foundational - Read the overview (plan step 1)

**Purpose**: Get a complete, checked list of categories from Kleinanzeigen's page. All stories build on it.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests (write first, must fail)

- [X] T002 Save `https://www.kleinanzeigen.de/s-kategorien.html` as `tests/fixtures/category_overview.html`. Trim it to the hidden menu (`nav` with the 15 top-level links) and every `ul.treelist` with all its entries; remove scripts, styles and everything else. Note the source URL and date in an HTML comment at the top. Check: 15 top-level and 149 subcategory entries on 2026-12-27 (research R1)
- [X] T003 [P] Create `tests/test_category_list.py` for `build_categories` with small hand-made groups: ID taken from the end of the link, as a whole number the search accepts as `category_id` (FR-003); parents and paths; website order with each subcategory after its parent; a parent and a subcategory with the same name (FR-002, FR-004, FR-005). One parametrized test with a broken list for each rule in data-model.md, "Completeness check", expecting `CategoryListUnavailable` with a reason (FR-008). Fails: the module does not exist
- [X] T004 Create `tests/test_category_overview.py`: load the fixture into a local Chromium page (pattern: `tests/test_extract_ads_astro.py`) and pass the result of `extract_overview` to `build_categories`. Expect as many categories as the fixture has tree entries, none doubled by the hidden menu, PCs (`228`) under Elektronik (`161`), and "Künstler/-in & Musiker/-in" with umlaut and `&` (FR-001, SC-001). A tree entry without a link comes back as an `OverviewEntry` with `None`, so that it isn't skipped silently. Fails: the module does not exist
- [X] T005 Add tests in `tests/test_category_overview.py` for `read_category_overview` with a stub browser manager, context and page, no browser: it opens the overview URL once; a status other than 200, a Playwright error (when getting the context, opening the page, loading it or taking the entries) and an exceeded time limit each raise `CategoryListUnavailable` with a reason that names the cause; page and context are given back in every case. A cleanup that fails or never finishes is logged and doesn't change the result (research R2). For the time limits, set the constants to a fraction of a second in the test instead of waiting. Fails: the function does not exist

### Implementation

- [X] T006 Create `utils/category_list.py` with the names listed above. Fields and rules: data-model.md `Category.id`, data-model.md `Category.name`, data-model.md `Category.parent_id`, data-model.md `Category.path`, and "Completeness check". T003 passes
- [X] T007 Create `extract_overview` in `scrapers/category_overview.py`, using only the category tree (research R1). T004 passes
- [X] T008 Add `read_category_overview` to `scrapers/category_overview.py`: one attempt with `get_context` and `release_context` of the browser manager, `wait_until="domcontentloaded"`, a limit of 10 seconds that also covers waiting for a context, and a separate limit of 5 seconds for the cleanup (research R2). Build the URL from `KLEINANZEIGEN_BASE_URL` in `utils/search_url.py`. T005 passes

**Checkpoint**: The categories can be read and checked. The API itself hasn't changed yet.

---

## Phase 3: User Story 1 - Get all categories in one request (Priority: P1) 🎯 MVP

**Goal**: `GET /categories` returns the full list and reads it at most once in 24 hours.

**Independent Test**: Request the list and compare it with Kleinanzeigen's overview; a search with an ID from the list returns that category (quickstart check 3, and the listing URLs in check 5; the rest of checks 2 and 5 needs US4).

### Tests for User Story 1 (write first, must fail)

- [X] T009 [P] [US1] Create `tests/test_category_directory.py` with a stub reader that counts its calls and a clock the test can set: without a list, `get()` reads and sets `read_at` to the current time; just under 24 hours later it returns the same list without reading; at 24 hours it reads again (FR-006, FR-007). Fails: the module does not exist
- [X] T010 [P] [US1] Create `tests/test_categories_endpoint.py` with a `TestClient` app (pattern: `tests/test_category_param.py`) and a stub in `app.state.category_directory`: the `200` body from contracts/categories-endpoint.md, with `parent_id` present as null for top-level categories; `503` with "Category list unavailable: " and the reason when the stub raises `CategoryListUnavailable`; `503` when the browser isn't running; `GET /` lists `/categories`; the API docs show no parameters, so the endpoint can't suggest or filter (FR-001, FR-002, FR-006, FR-008, FR-009). Also add `/categories` to the check for undeclared fields in `tests/test_response_schema.py`, which covers every public route. Fails: `CategoryList` does not exist yet; after T012, with 404
- [X] T011 [US1] Add a test in `tests/test_categories_endpoint.py` that starts the app with a stub in place of `OptimizedPlaywrightManager` in `main.py`: `app.state.category_directory` exists afterwards, and starting didn't read the overview. Starting the app changes state that other tests share (`app.state`, `main.browser_manager`, the event loop policy); restore all of it afterwards with pytest's `monkeypatch` or a fixture, also when the test fails. Fails: the directory does not exist

### Implementation for User Story 1

- [X] T012 [P] [US1] Create `CategoryList` and `CategoryDirectory` in `utils/category_directory.py`, with the 24 hours as a named constant. Fields: data-model.md `Category list.read_at`, data-model.md `Category list.categories`. A failed read simply raises for now; US3 adds the rest. T009 passes
- [X] T013 [P] [US1] Add the response models for `GET /categories` to `schemas.py`, with descriptions. Fields: data-model.md `Category.id`, data-model.md `Category.name`, data-model.md `Category.parent_id`, data-model.md `Category.path`, data-model.md `Category list.read_at`, data-model.md `Category list.categories`
- [X] T014 [US1] Create `routers/categories.py` with `GET /categories` as described in contracts/categories-endpoint.md, including the `503` in its API docs, and add it to `_ROUTER_MODULES` in `main.py`
- [X] T015 [US1] Create the directory in `lifespan` in `main.py`, with `read_category_overview` on the shared browser manager as its reader. T010 and T011 pass; before T014, T010 must have failed with 404

**Checkpoint**: A client can get all categories and search with their IDs. This is the MVP.

---

## Phase 4: User Story 2 - Tell categories with the same name apart (Priority: P1)

**Goal**: Categories with the same name have different paths.

**Independent Test**: In the full list, all paths are unique, and all entries with the same name have different paths (quickstart check 4).

Phase 2 already builds the paths, so this test should pass at once. If it fails, fix `utils/category_list.py` before moving on.

- [X] T016 [US2] Add tests in `tests/test_category_overview.py` on the fixture's full list: all IDs and paths are unique, and some names occur twice; "Elektronik" is `161` with the path "Elektronik" and `293` with "Dienstleistungen > Elektronik"; `401` has the path "Nachbarschaftshilfe > Nachbarschaftshilfe"; top-level categories have no parent and their name as path (FR-002, FR-004). Passes at once

**Checkpoint**: Real category names are protected by offline tests.

---

## Phase 5: User Story 3 - Rely on the list (Priority: P2)

**Goal**: The list stays available while the overview can't be read, and failures don't cause a flood of requests.

**Independent Test**: Make the overview unavailable after one read: the list still comes with its original date. Without an earlier list, the request fails with a clear error.

### Tests for User Story 3 (write first, must fail)

- [X] T017 [US3] Add tests in `tests/test_category_directory.py` for the failure rows of the table in data-model.md, "Category directory": an old list comes back with its original `read_at` when reading fails; within 5 minutes of a failure there is no new read, with an old list and without one, and without one the error repeats the reason; at 5 minutes it reads again; a success clears the failure (FR-007, FR-008, SC-004). Each failed read is logged once with its reason. Fails: every request reads again, and an old list isn't used
- [X] T018 [US3] Add tests in `tests/test_category_directory.py`: ten simultaneous `get()` calls cause one read, when it succeeds and when it fails; if the call that is reading gets cancelled, the next one reads and succeeds, without waiting 5 minutes (research R4). Fails: ten reads
- [X] T019 [P] [US3] Add tests in `tests/test_categories_endpoint.py` with a real `CategoryDirectory` and a stub reader: `200` with the original `read_at` when a later read fails, and `503` with the same reason twice in a row, with one read (FR-008). Fails: `503` in the first case, two reads in the second

### Implementation for User Story 3

- [X] T020 [US3] Remember the last failure in `utils/category_directory.py`, fall back to the old list, wait 5 minutes (named constant) before the next attempt, and log each failed read. Catch only `CategoryListUnavailable`. T017 and T019 pass
- [X] T021 [US3] Let simultaneous requests share one read in `utils/category_directory.py` with a lock, and check again after getting it (research R4). T018 passes

**Checkpoint**: `GET /categories` is complete.

---

## Phase 6: User Story 4 - Notice an unknown category ID (Priority: P2)

**Goal**: Both searches warn when the category ID isn't in the list.

**Independent Test**: The same search with `99999` and without a category returns the same listings, but only the first has a warning (quickstart checks 1, 5 and 7).

### Tests for User Story 4 (write first, must fail)

- [X] T022 [US4] Give the `client` fixture and the direct endpoint call in `tests/test_category_param.py`, and the app set up in `tests/test_response_schema.py`, a stub category directory that knows `228`. All existing tests still pass
- [X] T023 [US4] Add tests in `tests/test_category_param.py`, on both endpoints, for each row of the table in contracts/search-warning.md: the exact message for `99999`, with the stubbed listings unchanged and with no listings; no `warnings` field for `228`; none without a category, and the directory isn't asked; none when the directory raises `CategoryListUnavailable` (FR-010, FR-011, SC-005, SC-006). Fails: no warning
- [X] T024 [US4] Add tests in `tests/test_category_param.py`: on both endpoints, the search and the check run at the same time (each stub waits until the other has started, with a time limit of 1 second); on `GET /inserate`, warnings from the scraper stay in the response after the category message, and `warning_summary` is unchanged; on `GET /inserate-detailed`, details are fetched while the check is still running, and `detail_phase_time` doesn't include waiting for a check that takes longer than the details, while `time_taken` does. Fails: the check doesn't run. Also add, on both endpoints: when the search fails while the check is still running, the response and the log are the same as today, the answer doesn't wait for the check, and the check is cancelled
- [X] T025 [US4] Change the API docs test for `category_id` in `tests/test_category_param.py`, on both endpoints, to expect a pointer to `GET /categories` and a mention of the warning (FR-012). Fails: the description mentions neither

### Implementation for User Story 4

- [X] T026 [P] [US4] Create `unknown_category_warning` in `routers/category_check.py` with the message from contracts/search-warning.md. It returns nothing without a category or when the list is unavailable
- [X] T027 [P] [US4] In `schemas.py`, add `warnings` to `DetailedSearchResponse`, and say in the description of `warning_summary` that it counts only the scraper's own warnings (research R5)
- [X] T028 [US4] In `routers/inserate_ultra.py`, run the check together with the search and put its message first in `warnings`. If the search fails, cancel the check and keep today's error handling. T023 and T024 pass for `/inserate`
- [X] T029 [US4] Do the same in `routers/inserate_detailed_ultra.py`, together with the listing search, but wait for its result only when building the response. Measure `detail_phase_time` directly instead of as total minus search time; `time_taken` includes waiting for the check. Cancel the check if the request fails. Set `warnings` in both places that build a response (with and without listings). T023 and T024 pass for `/inserate-detailed`
- [X] T030 [US4] Update the description of `category_id` in `routers/search_parameters.py`: valid IDs come from `GET /categories`, and an unknown ID gives the search without a category plus a warning (FR-012). T025 passes

**Checkpoint**: All user stories work offline.

---

## Phase 7: Live checks and documentation (plan steps 5 and 6)

- [X] T031 [P] Create `tests/test_categories_live.py`, marked `integration`, for quickstart checks 1, 2, 5, 6 and 7, spaced out like `tests/test_category_live.py`. Don't rely on a freshly started API: check that `read_at` is less than 24 hours old, not that it matches the first request
- [X] T032 Start the API and run `uv run pytest -q -m integration tests/test_categories_live.py tests/test_category_live.py`; all must pass
- [X] T033 Restart the API, go through the table in `specs/003-list-categories/quickstart.md` by hand and record date, requests and counts in `specs/003-list-categories/research.md` (SC-001, SC-002, constitution VII)
- [X] T034 [P] Update `README.md`: `GET /categories` with an example response; "Finding a category ID" now goes from the list to a search in two requests (SC-003) and recommends using only IDs from the list; the warning, also in the response section; listings that carry a different ID (research R7); one list per process (research R3); a changelog entry in a new unreleased section above v0.2.0, without a version bump (FR-012). Move the steps for reading an ID from a URL to the `POST /convert-url` section and point its link there
- [X] T035 [P] Update the code map in `CLAUDE.md`: where categories are read, kept and checked
- [X] T036 Run `uv run pytest -q` and `uv run pre-commit run --all-files` as in T001; both must pass. The clone only holds committed changes, so commit first

---

## Phase 8: Refresh on request (added 2026-12-28, plan step 3b)

- [X] T037 [US3] Add tests in `tests/test_category_directory.py` for `refresh()`: it reads despite a current list and despite a failure less than 5 minutes ago; the new list is returned by `get()`; a failed refresh raises with the reason, and `get()` still returns the old list; simultaneous refreshes each read, but never at the same time (FR-013)
- [X] T038 [US3] Add tests in `tests/test_categories_endpoint.py`: `refresh=true` returns the new list, `503` with the reason when that read fails although there is an old list, and `refresh` is the only parameter in the API docs (FR-009, FR-013)
- [X] T039 [US3] Add `refresh()` to `utils/category_directory.py` and the parameter to `routers/categories.py`. T037 and T038 pass
- [X] T040 Add quickstart check 9 to `tests/test_categories_live.py`, run it, and record the result in `research.md`
- [X] T041 [P] Describe `refresh` in `README.md`, including the changelog entry

---

## Dependencies & Execution Order

```text
Setup (T001) ─► Read overview (T002–T008) ─► US1 (T009–T015) ─┬─► US2 (T016) ───────┐
                                                              ├─► US3 (T017–T021) ──┼─► Live and docs (T031–T036)
                                                              └─► US4 (T022–T030) ──┘
```

- **US2, US3 and US4** need US1, but not each other. US2 only needs the code from Phase 2.
- **US4 before US3** works, but until US3 is done, every category search would try to read the overview again during an outage. Don't release it that way.
- **Within a story**: tests come before the code that makes them pass. T004 needs T002; T014 needs T012 and T013; T015 needs T014; T028 and T029 need T026 and T027.
- **Live and docs**: T032 needs T031; T033 needs T032 to pass; T036 comes last.

### Parallel opportunities

- **Phase 2**: T003 alongside T002 and T004
- **US1**: T009 and T010; T012 and T013
- **US3**: T019 alongside T017 and T018
- **US4**: T026 and T027
- **Live and docs**: T031, T034 and T035
- US2, US3 and US4 as a whole, by different people

---

## Implementation Strategy

1. **MVP**: Phases 1 to 3. The bot can get the list and search with it; review here.
2. **Safeguard**: Phase 4 protects the paths.
3. **Reliable**: Phase 5 makes the list safe for unattended use.
4. **Complete**: Phase 6 adds the warning to both searches.
5. **Ship**: Phase 7 checks the live site and updates the documentation. Then open a pull request to `develop`. Merge it once the four automatic checks have passed (plan, "Merge condition").

Commit after each phase at the latest, with a test no later than the code it covers (constitution I). Suggested types: `feat:` for Phases 2, 3, 5 and 6, `test:` for Phase 4 and T031, `docs:` for T033 to T035.
