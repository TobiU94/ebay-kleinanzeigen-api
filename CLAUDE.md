# CLAUDE.md

FastAPI service that scrapes kleinanzeigen.de with Playwright (headless Chromium).

The rules for all work are in [`.specify/memory/constitution.md`](.specify/memory/constitution.md)
(test-first, clean code, SOLID, DRY, YAGNI, devcontainer, GitFlow). Human-facing workflow is in
[`CONTRIBUTING.md`](CONTRIBUTING.md). Read the constitution before planning any change.

## Git: strict GitFlow

- Never commit to `main` or `develop`. Branch from `develop` as `feature/<short-name>`
  (Spec Kit features: `feature/<NNN>-<short-name>`), one concern per branch.
- Don't push, merge or open pull requests unless asked. Pull requests target `develop`.
- This is a fork of `DanielWTE/ebay-kleinanzeigen-api`. Upstream changes come in on a
  `feature/sync-upstream` branch from `develop` that merges upstream `main` with a merge commit
  (never squash it); see CONTRIBUTING.md.
- Conventional Commits (`feat:`, `fix:`, `docs:`, `ci:`, `build:`, `test:`, `refactor:`).

## Running things

- The devcontainer (`.devcontainer/`) is the reference environment. On native Windows `uv sync`
  fails (`uvloop` doesn't build there); use the container:
  `docker build -f .devcontainer/Dockerfile -t kleinanzeigen-dev .` and run commands in it with
  the repository mounted.
- Offline tests (what CI runs): `uv run pytest -q`. Live tests carry the `integration` marker and
  need a running API: `uv run pytest -q -m integration`.
- Lint and format: `uv run pre-commit run --all-files` (Ruff plus whitespace/YAML/TOML/JSON checks;
  Spec Kit files are excluded). On a Windows bind mount every file looks executable, so Ruff
  reports EXE002 for all of them; run pre-commit on a clone inside the container
  (`git clone /workspaces/<repo> /tmp/c`) to see what CI sees.
- Start the API: `uv run uvicorn main:app --port 8000`.

## Code map

- Routers are registered from `_ROUTER_MODULES` in `main.py`. `GET /inserate` is
  `routers/inserate_ultra.py`, `GET /inserate-detailed` is `routers/inserate_detailed_ultra.py`;
  both use `scrapers/inserate_ultra_optimized.py`, which also serves `POST /inserate-by-url`.
- Response models live in `schemas.py`. A new request or response field needs a model change
  there, or FastAPI drops it from the response.
- `GET /inserate` returns listings under `results`, `GET /inserate-detailed` under `data`. Both
  report Kleinanzeigen's hit count as `total_results` (from the page breadcrumb).
- `utils/search_url.py` builds the Kleinanzeigen URL for both structured searches; a new filter goes
  there. Parameters both search endpoints share are declared once in `routers/search_parameters.py`
  (`category_id`, `sort` and `offer_type`).
- `GET /categories` is `routers/categories.py`. `scrapers/category_overview.py` reads the overview
  page, `utils/category_list.py` builds the list and rejects an incomplete one, and
  `utils/category_directory.py` keeps it for 24 hours (one instance in `app.state`, created in
  `main.py`). `routers/category_check.py` has the warning about unknown IDs for both searches.
- `tests/conftest.py` has the stubs for running the scraper offline and recording requested URLs.
- `utils/parse_kleinanzeigen_url.py` backs `POST /convert-url`.

## Working with Kleinanzeigen

- Behave like the website (constitution VII). Kleinanzeigen silently ignores URL parts it doesn't
  understand and redirects unknown categories to the uncategorized search, so a filter test must
  check that the filter changes the result count (`total_results`), not just that results come
  back.
- Before changing URLs, selectors or parsing, check the live site and record the URLs and
  observed counts in the feature's `research.md`. The results page shows
  `"<from> - <to> von <total>"`; listing links end in `-<category_id>-<location_id>`.
- On Windows, `curl` to kleinanzeigen.de may fail the certificate revocation check; add
  `--ssl-no-revoke`.

## Spec Kit

Behaviour changes go through `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` →
`/speckit-tasks` → `/speckit-implement`. Feature docs live in `specs/<NNN>-<name>/`.
Tooling, CI and documentation changes don't need a spec.

Bugs go through `/speckit-bug-assess` → `/speckit-bug-fix` → `/speckit-bug-test` on a
`feature/fix-<slug>` branch; the reports live in `.specify/bugs/<slug>/`. Write the test that
reproduces the bug before changing the code, although `/speckit-bug-fix` doesn't demand it.

To decide whether an idea is worth a spec, there is `/speckit-assess-intake` → `-research` →
`-define` → `-shape` → `-decide` (optional; reports in `.specify/assessments/<slug>/`). It is not
for bugs. Both command sets come from Spec Kit's `bug` and `assess` extensions (vendored; don't edit
them).
