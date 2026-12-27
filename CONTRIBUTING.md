# Contributing

Thanks for helping out. This page covers how to set up, how changes flow through the repository,
and what a pull request needs before it can be merged. The binding rules are in the project
constitution, [`.specify/memory/constitution.md`](.specify/memory/constitution.md); where this
page and the constitution disagree, the constitution wins.

## 1. Set up the devcontainer

The devcontainer in [`.devcontainer/`](.devcontainer/) is the only supported development
environment. It pins Python, `uv`, all Python dependencies and Playwright's Chromium, so everyone
works with exactly the same tools as CI.

You need Docker and an editor that supports devcontainers (VS Code with the *Dev Containers*
extension, or the `devcontainer` CLI).

1. Clone the repository and open it in your editor, then run **Dev Containers: Reopen in
   Container**. The first build takes a few minutes.

   **On Windows**, use **Dev Containers: Clone Repository in Container Volume** instead. A folder
   mounted from Windows makes every file look executable inside the container (Ruff then fails with
   EXE002 on every Python file), and file access is much slower.
2. Install the git hooks once: `uv run pre-commit install`.
3. Inside the container, check that everything works:

   ```sh
   uv run pytest -q
   ```

4. To open pull requests from the terminal, log in to the GitHub CLI: `gh auth login`. The login is
   stored in the container, so repeat it after a rebuild. In a fork, also run
   `gh repo set-default <owner>/<repo>` with your fork, so pull requests don't go to the upstream
   repository.

To start the API inside the container (port 8000 is forwarded to your machine):

```sh
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Running on your machine without the container may work, but it isn't supported. On native
Windows it doesn't work at all, because the `uvloop` dependency can't be installed there.

If you need a new tool or a different version, change [`.devcontainer/Dockerfile`](.devcontainer/Dockerfile)
in the same pull request and keep every version pinned.

## 2. Branches (GitFlow)

| Branch | Purpose | Created from | Merged into |
|---|---|---|---|
| `main` | Released code; every merge is tagged `vX.Y.Z` | – | – |
| `develop` | Integration of the next release | – | – |
| `feature/<short-name>` | Any change: features, fixes, docs, CI | `develop` | `develop` (squash merge) |
| `release/<version>` | Preparing a release: version, changelog, last fixes | `develop` | `main` (tagged) and `develop` |
| `hotfix/<version>` | Urgent fix for a released version | `main` | `main` (tagged) and `develop` |

- Never commit or force-push to `main` or `develop` directly.
- One concern per branch. If you notice something unrelated, open a separate branch.
- Spec Kit features use `feature/<NNN>-<short-name>`, matching their directory in `specs/`.

```sh
git switch develop && git pull
git switch -c feature/<short-name>
```

### Syncing from the upstream repository

This repository is a fork of `DanielWTE/ebay-kleinanzeigen-api`. Don't use GitHub's
**Sync fork** button on `main`; upstream changes come in through `develop`:

```sh
git remote add upstream https://github.com/DanielWTE/ebay-kleinanzeigen-api.git  # once
git fetch upstream
git switch -c feature/sync-upstream develop
git merge --no-ff upstream/main
```

Run the tests and pre-commit in the devcontainer, then open a pull request into `develop` and merge
it with **Create a merge commit**.

## 3. Changing API behaviour: use Spec Kit

Anything that changes what the API does (endpoints, parameters, responses, scraping) starts as a
Spec Kit feature. Tooling, CI and documentation changes don't need one.

| Step | Command | Produces |
|---|---|---|
| Describe the feature | `/speckit-specify <description>` | `specs/<NNN>-<name>/spec.md` |
| Resolve open questions | `/speckit-clarify` | updated spec |
| Plan it | `/speckit-plan` | `plan.md`, `research.md`, contracts, quickstart |
| Break it into tasks | `/speckit-tasks` | `tasks.md` |
| Build it | `/speckit-implement` | code and tests |
| Wrap it up after the merge | `/feature-wrapup <NNN>` | report, docs pull request, deleted branches |

The commands are Claude Code skills in [`.claude/skills/`](.claude/skills/). Each plan must pass
the Constitution Check before work starts.

## 4. Write the test first

- Write a test that fails, make it pass with the smallest change, then clean up.
- A bug fix starts with a test that reproduces the bug.
- Default tests run offline: no network, no running server. Use saved HTML in `tests/fixtures/`.
- Tests that need the live site or a running API get the `integration` marker:

  ```sh
  uv run pytest -q                 # offline tests (what CI runs)
  uv run pytest -q -m integration  # live tests; start the API first
  ```

- If you change how the API talks to Kleinanzeigen (URLs, selectors, parsing), check the change
  against the live site and write down the URLs and results in the pull request or the feature's
  `research.md`. A filter test must show that the filter changes the results, because
  Kleinanzeigen silently ignores parameters it doesn't understand.

## 5. Code style

- Clear English names, small functions that do one thing, type hints on new and changed functions.
- Keep the pieces separate: routers don't build URLs or parse HTML, parsers don't fetch pages.
- Don't copy logic; extract it into a shared function.
- Build only what the spec asks for.
- Use the logger, not `print`; don't swallow exceptions.

Formatting and linting run through pre-commit (Ruff plus whitespace, YAML and TOML checks). With
the hooks installed they run on every commit; to check everything at once:

```sh
uv run pre-commit run --all-files
```

## 6. Commits

Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `ci:`,
`build:`, `test:`, `refactor:`, `style:`. Say *why* in the body when it isn't obvious.

## 7. Pull requests

Open the pull request against `develop` (or against `main` and `develop` for release and hotfix
branches).

How to merge:

- `feature/*` into `develop`: **Squash and merge**. Delete the branch afterwards and don't keep
  working on it.
- `release/*` and `hotfix/*` into `main` and `develop`, and syncing from the upstream repository:
  **Create a merge commit**. Squashing would cut the shared history, and the next sync or release
  would conflict on every file both sides changed. For the same reason, `develop` must not require
  a linear history.

Before asking for review, check:

- [ ] Branch is `feature/…` (or `release/…`, `hotfix/…`) and carries one concern.
- [ ] `uv run pytest -q` and `uv run pre-commit run --all-files` pass inside the devcontainer.
- [ ] New behaviour has tests that were written first.
- [ ] Live-site checks are recorded, if the change touches how the API talks to Kleinanzeigen.
- [ ] No copied logic, no unused code.
- [ ] README updated for user-visible changes, with a changelog entry if requests or responses
      changed.
