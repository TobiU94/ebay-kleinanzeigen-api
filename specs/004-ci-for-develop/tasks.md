# Tasks: Automatic Checks for Pull Requests to develop

**Input**: Design documents from `specs/004-ci-for-develop/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [contracts/checks.md](contracts/checks.md), [quickstart.md](quickstart.md)

**Tests**: Two corrections to existing tests start with a failing test (T033, T035). Everything else lives in GitHub, so it's proven with the scenarios from quickstart.md (plan, Complexity Tracking).

**Organization**: Tasks are grouped by user story. User stories 1 and 2 go into one pull request; user story 3 is finished after it's merged.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files or branches, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1, US2, US3)
- **(owner)**: Needs the repository owner, either for a GitHub setting or for a decision to merge
- T033 to T038 were added after the analysis on 2026-12-27. They stand where they have to be done, so the numbers aren't in order there.
- Paths are relative to the repository root. Pushing and opening pull requests needs the owner's go-ahead (`CLAUDE.md`).

---

## Phase 1: Setup

**Purpose**: Start from the current devcontainer.

- [X] T001 Merge `develop` into `feature/004-ci-for-develop`; this brings in #13, which changes `.devcontainer/Dockerfile` and `CONTRIBUTING.md`
- [X] T002 Run `uv run pytest -q`, and run `uv run pre-commit run --all-files` in a fresh clone (`CLAUDE.md`); both must pass before `.github/workflows/ci.yml` is changed

---

## Phase 2: Foundational

**Purpose**: Make the existing tests trustworthy, and make publishing safe before the workflow runs for more branches. Otherwise every merge into `develop` would publish an image (research R5).

**⚠️ CRITICAL**: T004 must be done before T005.

### Tests and lint (research R9, R10)

- [X] T033 Add a test in `tests/test_extract_ads_astro.py`: `_extract` gets a page with an image from a local HTTP server on `127.0.0.1`, and the server must receive no request (FR-007). Don't use a Kleinanzeigen address, so the failing test doesn't contact it either. Fails: the server receives a request
- [X] T034 In `_extract` in `tests/test_extract_ads_astro.py`, block every request of the page before its content is set. T033 passes
- [X] T035 Add a test in `tests/test_extract_ads_astro.py`: when starting Chromium raises an error, `_extract` passes it on. Turn a `pytest.skip.Exception` into a failure explicitly, otherwise the test itself would only be skipped. Fails: `_extract` skips
- [X] T036 Remove the skip from `_extract` in `tests/test_extract_ads_astro.py`, so that a missing browser makes the tests fail. T035 passes
- [X] T037 [P] Add the hook `check-json` to `.pre-commit-config.yaml`. In a fresh clone, confirm that lint passes, and that it fails when a comma is missing in `.devcontainer/devcontainer.json`

### Publishing

- [X] T003 In `.github/workflows/ci.yml`, replace the `build` job with `production-image`, which builds the root `Dockerfile` with `push: false`, has no registry login and no `packages: write`, and doesn't wait for other jobs
- [X] T004 In `.github/workflows/ci.yml`, add a `publish` job that needs `test`, `lint` and `production-image`, runs only for a push to `main` or a `v*.*.*` tag, and is the only job with `packages: write`, the registry login and the image tags from the old `build` job (FR-005, FR-006)

**Checkpoint**: Images are published for the same events as before, and by one job only.

---

## Phase 3: User Story 1 - See whether a pull request is safe to merge (Priority: P1) 🎯 MVP

**Goal**: Every pull request into `develop` or `main` shows its check results by itself.

**Independent Test**: A pull request into `develop` with a failing test shows a failed check; one without shows only passed ones (quickstart scenarios 1, 2, 3 and 5).

- [X] T005 [US1] In `.github/workflows/ci.yml`, add `develop` to the branches of both `push` and `pull_request`; keep the tag trigger, and add no path filters (FR-001, FR-002; spec, edge case "Changes to documentation only")
- [X] T006 [US1] In `.github/workflows/ci.yml`, remove `needs: lint` from `test`, so that a lint error doesn't hide test failures (research R2)
- [X] T007 [US1] In `.github/workflows/ci.yml`, add a `devcontainer` job that builds `.devcontainer/Dockerfile` with the repository root as context and without publishing, and add it to the `needs` of `publish`
- [X] T008 [US1] In `.github/workflows/ci.yml`, cancel outdated runs of the same pull request with `concurrency`; one group per pull request. Every other run gets a group of its own (for example with the run ID), because in a shared group GitHub drops a waiting run even when cancelling is off (research R4)
- [X] T009 [US1] In `.github/workflows/ci.yml`, rename the workflow from "Docker Build and Push" to `CI`, and check that the job names match `specs/004-ci-for-develop/contracts/checks.md` exactly. In `.claude/skills/feature-wrapup/SKILL.md`, check F1, change "the Docker workflow" to "the `CI` workflow"

**Checkpoint**: The workflow has four independent checks and a separate `publish` job. Tests and lint still run outside the devcontainer.

---

## Phase 4: User Story 2 - Get the same result everywhere (Priority: P2)

**Goal**: Tests and lint run in the environment defined in `.devcontainer/`.

**Independent Test**: A pull request that only breaks `.devcontainer/Dockerfile` makes the checks fail (quickstart scenario 4).

- [X] T010 [US2] Create the local action `.github/actions/build-devcontainer/action.yml`: set up Buildx, build `.devcontainer/Dockerfile` with the runner's user ID as `USER_UID`, and load the image under a fixed name. It reads the cache of its own scope and writes it only if an input says so (research R3, R4)
- [X] T011 [US2] In `.github/workflows/ci.yml`, use this action in the `devcontainer` job, which writes the cache only on pushes to `develop` and `main`
- [X] T012 [US2] In `.github/workflows/ci.yml`, give `production-image` its own cache scope, written only on pushes to `develop` and `main`; `publish` only reads it
- [X] T013 [US2] In `.github/workflows/ci.yml`, change `test` to build the image with the action and run `uv run --frozen pytest -q` in it, with the repository mounted; remove the Python, uv and Chromium setup steps (FR-004)
- [X] T014 [US2] In `.github/workflows/ci.yml`, change `lint` the same way to run `uv run --frozen pre-commit run --all-files --show-diff-on-failure`; remove the Python setup, the pre-commit cache and `pre-commit/action` (FR-004)
- [X] T015 [US2] Run lint as in T002, commit, push the branch and open the pull request into `develop`. Do quickstart scenario 1, and record the test numbers from GitHub and from the devcontainer for the same commit in `specs/004-ci-for-develop/research.md`; they must match (SC-003). Merge the latest `develop` into the branch before comparing, because GitHub tests the branch already merged with `develop`. If no run starts, look at the repository's Actions tab first (research R1)

**Checkpoint**: The feature's own pull request shows four passed checks.

### Prove that failures are reported

Each task uses its own throwaway branch from `feature/004-ci-for-develop` and a pull request into `develop`. Note the result in the feature's pull request, then close the throwaway one without merging and delete its branch.

- [X] T016 [P] [US1] Quickstart scenario 2: make a test in `tests/test_search_url.py` fail; `test` fails and names it
- [X] T017 [P] [US1] Quickstart scenario 3: add an unused import to `main.py`; `lint` fails, and `test` still reports its own result
- [X] T018 [P] [US2] Quickstart scenario 4: add a failing `RUN` line to `.devcontainer/Dockerfile`; `devcontainer`, `test` and `lint` fail
- [X] T019 [P] [US1] Quickstart scenario 5: add a failing `RUN` line to the root `Dockerfile`; only `production-image` fails
- [X] T020 [US1] Add the duration of the first run without a cache to `specs/004-ci-for-develop/research.md`, R4. If it's over 10 minutes, find the slowest step and agree on a fix with the owner before merging (SC-004)

**Checkpoint**: All four kinds of failure are reported (SC-002).

---

## Phase 5: User Story 3 - Can't merge a broken change by accident (Priority: P2)

**Goal**: Broken or unfinished changes can't be merged, and nobody can push directly to `develop` or `main`.

**Independent Test**: Merging a pull request with a failed check and pushing directly to `develop` are both refused (quickstart scenarios 6, 7 and 8).

### Already done on 2026-12-27

- [X] T021 [US3] (owner) Create the active ruleset `develop` with the settings in `specs/004-ci-for-develop/contracts/checks.md`, without the required checks
- [X] T022 [US3] (owner) Create the active ruleset `main` with the same settings
- [X] T023 [US3] Read both rulesets back through the GitHub API and compare them with `specs/004-ci-for-develop/contracts/checks.md`

### Before the merge

- [X] T038 [US3] (owner) Limit the allowed merge methods in the rulesets: squash and merge commit for `develop`, merge commit only for `main` (`specs/004-ci-for-develop/contracts/checks.md`). Read them back through the GitHub API
- [X] T024 [US3] Add a section on the automatic checks to `CONTRIBUTING.md`: which checks run when, the owner's settings including approval for first-time contributors, and how to switch a ruleset off and on in an emergency (FR-010). In "Syncing from the upstream repository", add that for conflicts in `ci.yml` our version is kept and only useful changes, such as newer tool versions, are carried over. Link to it from section 7, "Pull requests"
- [X] T025 [US3] (owner) Review the pull request and squash-merge it into `develop`, once T016 to T020, T024 and T038 are done

### After the merge

- [X] T026 [US3] Quickstart scenario 9: the run on `develop` passes all four checks, and no new image appears in the package registry
- [X] T027 [US3] (owner) In the ruleset `develop`, require `test`, `lint`, `devcontainer` and `production-image` with GitHub Actions as the source; leave "Require branches to be up to date before merging" off (`specs/004-ci-for-develop/contracts/checks.md`)
- [X] T028 [US3] Quickstart scenarios 6 and 7: with a throwaway pull request whose test fails, the owner can't merge; then confirm through the API that the ruleset is active, and check that a direct push to `develop` is refused
- [X] T029 [US3] Quickstart scenario 8: a passing pull request that is behind `develop` can be merged without an approval or an update, and *Create a merge commit* is offered (FR-009)

**Checkpoint**: `develop` is fully protected.

---

## Phase 6: Wrap-up

- [X] T030 Collect the duration of a pull request run with a cache and the results of T026 to T029. Then the owner starts `/feature-wrapup 004` and passes them on; the command creates the branch `feature/004-wrapup` itself and, once approved, records them in `specs/004-ci-for-develop/research.md`. Its pull request lists T031 and T032 as carried over

### Carried over to the next release

Everything else was finished on 2026-12-28. These two tasks stay open until a release has brought the new workflow to `main`; don't do them earlier (research R7).

- [ ] T031 Quickstart scenario 10: the image is published from `main` only after all four checks passed (FR-006)
- [ ] T032 (owner) Require the same four checks in the ruleset `main`, as in T027 (`specs/004-ci-for-develop/contracts/checks.md`)

---

## Dependencies & Execution Order

- **Setup** (T001, T002) → **Foundational** (T033 to T037, then T003, T004) → **US1** (T005 to T009) → **US2** (T010 to T015) → **proof** (T016 to T020) → **guide and settings** (T024, T038) → **merge** (T025) → **rest of US3** (T026 to T029) → **wrap-up** (T030)
- **US2 builds on US1**: it changes the same jobs in the same file.
- **US3 needs US1**: a check can only be required once it reports results. The rulesets themselves (T021 to T023) didn't depend on anything.
- **T024** only touches `CONTRIBUTING.md` and can be done any time after T009.
- **T038** is a GitHub setting and can be done at any time before T025.
- **T031 and T032** wait for the next release and don't hold up finishing the feature.

## Parallel Opportunities

Most tasks change `ci.yml` and have to be done one after the other. Exceptions:

- T016, T017, T018 and T019 use separate branches and can run at the same time.
- T024 can be written while those runs are in progress.
- T037 touches a different file from T033 to T036, and T038 is a GitHub setting.

## Implementation Strategy

**MVP**: Phases 1 to 3. After them, every pull request into `develop` already shows four results. T016, T017 and T019 can prove that much without user story 2.

**Recommended**: Do user stories 1 and 2 in one pull request, as planned. User story 2 rewrites the `test` and `lint` jobs, so a separate pull request would mean reviewing them twice.
