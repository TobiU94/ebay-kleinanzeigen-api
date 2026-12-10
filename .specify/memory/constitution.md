# Kleinanzeigen API Constitution

## Core Principles

### I. Test-First Development (NON-NEGOTIABLE)

- Every change in behaviour MUST start with a test that fails for the right reason (red), then the
  smallest code that makes it pass (green), then cleanup with all tests still green (refactor).
- A bug fix MUST start with a test that reproduces the bug.
- In a pull request, the test for a behaviour MUST be committed no later than the code that
  implements it.
- Every functional requirement in a feature spec (FR-xxx) MUST be covered by at least one named test.
- Tests MUST run offline by default: no network and no running server. HTML from Kleinanzeigen is
  tested through saved fixtures in `tests/fixtures/`, loaded into a local headless browser where
  needed.
- Tests that need the live site or a running API MUST be marked `integration`; they are excluded
  from the default run and MUST NOT be the only test for any behaviour.
- A failing or flaky test MUST NOT be skipped or deleted to get a change merged; it is fixed or the
  change is not merged.

Rationale: the scraper depends on a website that changes without notice. Fast offline tests catch
regressions in our code; marked live tests catch changes on Kleinanzeigen's side.

### II. Clean Code

- Names MUST say what a thing is or does, in English. No unexplained abbreviations.
- A function MUST do one thing. Functions over 40 lines or with more than 3 levels of nesting MUST
  be split or justified in review.
- Public functions and all new or changed functions MUST have type hints.
- Values with meaning (URLs, selectors, limits, timeouts) MUST be named constants, not literals in
  logic.
- Comments MUST explain *why*, not *what*. Commented-out code MUST NOT be committed.
- Errors MUST NOT be swallowed. Catch the narrowest exception that can occur; a broad catch is only
  allowed at the request boundary, and it MUST log the error before answering.
- Output goes through the logger, never `print`.
- Code that the running application never loads or calls MUST NOT be added. A change that touches
  such code MUST delete it instead of editing it.
- The pre-commit hooks (Ruff check and format, whitespace, YAML and TOML checks) MUST pass. Ruff
  rules may only be ignored in `pyproject.toml`, not with inline `noqa` comments.

Rationale: contributors join and leave this project; the code has to be readable without its author.

### III. SOLID Design

- **Single responsibility**: building URLs, fetching pages, extracting listings and shaping API
  responses are separate units. A router MUST NOT build Kleinanzeigen URLs or parse HTML; a parser
  MUST NOT fetch pages.
- **Open/closed**: a new filter or endpoint MUST be added by extending these units (a new parameter,
  a new function), not by copying a working one and changing it.
- **Liskov substitution**: a replacement for a component (for example a test stub for the browser
  manager) MUST accept the same inputs and return the same shape as the real one.
- **Interface segregation**: functions MUST take the arguments they use, not a large object they
  pick a few fields from.
- **Dependency inversion**: routers and scrapers MUST receive the browser manager and other
  resources from the caller (as `app.state` does today) and MUST NOT create them, so tests can pass
  in stubs.

Rationale: separated units are what make Principle I possible. A pure URL builder can be tested
offline; one buried in a page-fetching loop cannot.

### IV. DRY: One Source of Truth

- Every piece of knowledge MUST live in exactly one place: the Kleinanzeigen URL format, the
  listing selectors, the response shape, the Python and tool versions.
- Two endpoints that do the same thing MUST call the same function. Copying a block of logic to a
  second place is a review blocker; extract it instead.
- Duplication is only removed when the copies really mean the same thing. Code that merely looks
  alike but changes for different reasons stays separate.

Rationale: the repository once held three drifted copies of the search-URL builder, only one of
them in use and no way to tell which, until they were deleted. Copies are cheap to make and
expensive to keep in step.

### V. YAGNI and Simplicity

- Build what the current spec asks for, nothing more. No options, parameters, abstractions or
  configuration "for later".
- Prefer the standard library and existing dependencies. A new dependency MUST be justified in the
  plan's Complexity Tracking table.
- The simplest design that meets the spec wins. Extra complexity MUST be justified in that table,
  stating the simpler alternative and why it was rejected.
- Performance optimisations MUST be backed by a measurement that shows the problem.

Rationale: every abstraction is code someone has to read, test and keep in step with Kleinanzeigen.

### VI. Vendored, Strictly Defined Devcontainer (NON-NEGOTIABLE)

- The development environment MUST be fully defined in `.devcontainer/` in this repository:
  `devcontainer.json` plus a `Dockerfile`. Building it MUST NOT depend on configuration hosted
  elsewhere.
- Everything MUST be pinned. That covers the base image (by digest), `uv`, Playwright's Chromium,
  and any devcontainer features (by exact version; otherwise install the tool in the Dockerfile).
  Python dependencies come from `uv sync --frozen`.
- The Python version MUST be read from `.python-version`; it and the production `Dockerfile` MUST
  agree.
- The devcontainer is the reference environment. The definition of "tests pass" is "tests pass in
  the devcontainer"; CI MUST build the same devcontainer and run the checks inside it.
- Toolchain changes (versions, system packages, tools) MUST be made in `.devcontainer/` in the same
  pull request that needs them. Instructions to install something on the host are not allowed.
- Running outside the devcontainer is allowed but not supported. Problems that only occur on a host
  setup (for example `uvloop` not building on Windows) are not bugs.

Rationale: a contributor on any OS with Docker gets the exact environment CI uses, so "works on my
machine" problems can't reach a review.

### VII. Faithful to Kleinanzeigen

- The API MUST return what the Kleinanzeigen website shows for the same filters. It MUST NOT add,
  drop or reinterpret filters on its own.
- Any change to how the API talks to Kleinanzeigen (URL format, selectors, parsing) MUST be checked
  against the live site before merge. The checked URLs and observed results MUST be recorded in the
  feature's `research.md` or the pull request.
- A test for a filter MUST check that the filter changes the result, not only that results come
  back, because Kleinanzeigen silently ignores parameters it doesn't understand.

Rationale: users compare our results with the website. A filter that is quietly ignored produces
plausible but wrong data, which is the worst failure a scraper can have.

### VIII. Strict GitFlow (NON-NEGOTIABLE)

- `main` holds released code only. It changes only by merging a `release/*` or `hotfix/*` branch,
  and every such merge MUST be tagged `vMAJOR.MINOR.PATCH`.
- `develop` is the integration branch. It changes only through pull requests from `feature/*`
  branches and through the back-merges of `release/*` and `hotfix/*` branches.
- All other work happens on `feature/<short-name>`, branched from `develop` and merged back into
  `develop` by pull request. Spec Kit features use `feature/<NNN>-<short-name>`, matching their
  `specs/` directory.
- `release/<version>` branches start from `develop`, receive only version bumps, changelog entries
  and fixes for the release, and are merged into `main` (tagged) and back into `develop`.
- `hotfix/<version>` branches start from `main`, fix one production problem, and are merged into
  `main` (tagged) and back into `develop`.
- Direct commits and force-pushes to `main` and `develop` are forbidden. Both branches MUST be
  protected on the remote.
- A branch carries one concern. Unrelated changes go on separate branches.
- Feature pull requests are squash-merged into `develop`. Release and hotfix branches are merged
  with a merge commit (`--no-ff`), so `main` and `develop` keep a shared history. `develop` MUST NOT
  require a linear history, because those merge commits have to reach it.
- This repository is a fork. Upstream changes MUST arrive through `develop`: a
  `feature/sync-upstream` branch from `develop` merges the upstream `main` with a merge commit and
  is merged into `develop` with a merge commit, never squashed. `main` MUST NOT be synced from
  upstream directly; upstream changes reach it with the next release.

Rationale: `main` always matches what was released and tagged, `develop` always holds the next
release, and every change reaches either one through a reviewed pull request.

## Technology & Quality Constraints

- **Language**: Python, version as in `.python-version` (currently 3.14).
- **Dependencies**: managed with `uv`; `uv.lock` is committed and every install uses `--frozen`.
- **Stack**: FastAPI for the API, Playwright with headless Chromium for fetching, pytest with
  `pytest-asyncio` for tests. Replacing any of these is a MAJOR amendment of this section.
- **Formatting and linting**: pre-commit, with hook versions pinned in `.pre-commit-config.yaml`
  and Ruff rules configured in `pyproject.toml`. Vendored Spec Kit files are excluded.
- **Secrets**: none are committed. Configuration comes from environment variables.
- **Production image**: the root `Dockerfile` stays separate from the devcontainer, but shares its
  Python version and dependency lock.

## Development Workflow & Quality Gates

- Branching, merging and releasing follow Principle VIII.
- Commit messages follow Conventional Commits (`feat:`, `fix:`, `docs:`, `ci:`, `build:`, `test:`,
  `refactor:`, `style:`), as the history already does.
- Every change to the API's behaviour (endpoints, parameters, responses, scraping) goes through
  Spec Kit: spec → clarify → plan → tasks → implement. Every plan MUST include a Constitution
  Check against this document. Tooling, CI and documentation changes do not need a spec.
- A pull request MUST NOT be merged unless all of the following hold, checked in CI inside the
  devcontainer:
  1. `uv run pytest -q` passes.
  2. `uv run pre-commit run --all-files` passes.
  3. The devcontainer image builds.
- A reviewer MUST confirm before merge that new behaviour came with tests (Principle I), that
  live-site checks are recorded where needed (Principle VII), and that no copied logic was added
  (Principle IV).
- User-visible changes MUST be documented in the README, with a changelog entry for any change to
  request or response shapes.

## Governance

- This constitution overrides other conventions in this repository. Where a document or habit
  disagrees with it, the constitution wins.
- **Existing code**: the principles apply to all new and changed code. Existing code is brought in
  line when a change touches it. Large rewrites purely for compliance need their own spec.
- **Amendments**: proposed in a pull request that changes this file. The pull request states the
  reason and the version bump, and updates any affected templates or open plans.
- **Versioning**: semantic. MAJOR for removing or redefining a principle; MINOR for adding a
  principle or section, or materially expanding one; PATCH for wording and clarifications.
- **Compliance**: every plan's Constitution Check and every pull request review checks against the
  current version. A deviation is only acceptable when it is recorded with its reason in the plan's
  Complexity Tracking table.

**Version**: 1.2.0 | **Ratified**: 2026-12-10 | **Last Amended**: 2026-12-10
