# CLAUDE.md

FastAPI service that scrapes kleinanzeigen.de with Playwright (headless Chromium).

The rules for all work are in [`.specify/memory/constitution.md`](.specify/memory/constitution.md)
(test-first, clean code, SOLID, DRY, YAGNI, devcontainer, GitFlow). Human-facing workflow is in
[`CONTRIBUTING.md`](CONTRIBUTING.md). Read the constitution before planning any change.

## Git: strict GitFlow

- Never commit to `main` or `develop`. Branch from `develop` as `feature/<short-name>`
  (Spec Kit features: `feature/<NNN>-<short-name>`), one concern per branch.
- Don't push, merge or open pull requests unless asked. Pull requests target `develop`.
- Conventional Commits (`feat:`, `fix:`, `docs:`, `ci:`, `build:`, `test:`, `refactor:`).

## Running things

- The devcontainer (`.devcontainer/`) is the reference environment. On native Windows `uv sync`
  fails (`uvloop` doesn't build there); use the container:
  `docker build -f .devcontainer/Dockerfile -t kleinanzeigen-dev .` and run commands in it with
  the repository mounted.
- Offline tests (what CI runs): `uv run pytest -q`. Live tests carry the `integration` marker and
  need a running API: `uv run pytest -q -m integration`.
- Start the API: `uv run uvicorn main:app --port 8000`.

## Code map: what is actually live

- `main.py` imports `routers.inserate_ultra as inserate` and
  `routers.inserate_detailed_ultra as inserate_detailed`. So `GET /inserate` is
  `routers/inserate_ultra.py` and `GET /inserate-detailed` is `routers/inserate_detailed_ultra.py`.
  Both use `scrapers/inserate_ultra_optimized.py`, which also serves `POST /inserate-by-url`.
- `routers/inserate.py`, `routers/inserate_detailed.py` and `scrapers/inserate.py` are never
  loaded. Don't edit them; if a change touches them, delete them instead (constitution II).
- `GET /inserate` returns listings under `results`; `GET /inserate-detailed` under `data`.
  The README example shows `data` for both, which is wrong for `/inserate`.
- `utils/parse_kleinanzeigen_url.py` backs `POST /convert-url`.

## Working with Kleinanzeigen

- Behave like the website (constitution VII). Kleinanzeigen silently ignores URL parts it doesn't
  understand and redirects unknown categories to the uncategorized search, so a filter test must
  check that the filter changes the result count, not just that results come back.
- Before changing URLs, selectors or parsing, check the live site and record the URLs and
  observed counts in the feature's `research.md`. The results page shows
  `"<from> - <to> von <total>"`; listing links end in `-<category_id>-<location_id>`.
- On Windows, `curl` to kleinanzeigen.de may fail the certificate revocation check; add
  `--ssl-no-revoke`.

## Spec Kit

Behaviour changes go through `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` →
`/speckit-tasks` → `/speckit-implement`. Feature docs live in `specs/<NNN>-<name>/`.
Tooling, CI and documentation changes don't need a spec.
