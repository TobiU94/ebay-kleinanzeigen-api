# Implementation Plan: Automatic Checks for Pull Requests to develop

**Branch**: `feature/004-ci-for-develop` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/004-ci-for-develop/spec.md`

## Summary

Extend the existing GitHub Actions workflow so that four independent checks run on every pull request into `develop` and `main`, and again after every merge. Tests and lint run inside the image built from `.devcontainer/`. Publishing moves into its own job that only runs for `main` and version tags, after all four checks. Both branches are already protected against direct pushes; once the checks have proven themselves on real pull requests, the owner makes them required. The background for each decision is in [research.md](research.md).

## Trajectory

Each stage is useful by itself and is finished before the next one starts.

| Stage | What happens | Done when | Who |
|---|---|---|---|
| 1. Prepare | Merge `develop` into this branch; it lacks #13, which changes the devcontainer and CONTRIBUTING.md. | The branch contains the current devcontainer. | Developer |
| 2. Checks | Correct the offline tests and add the JSON check to lint (T033 to T037). Rework `ci.yml`: new triggers, four parallel checks, tests and lint in the devcontainer, separate `publish` job. | The pull request for this feature shows four passed checks (user stories 1 and 2). | Developer |
| 3. Prove it | Break each check on purpose in a throwaway pull request; measure how long a run takes. | All four failures are reported (SC-002) and the times are recorded (SC-004). | Developer |
| 4. Document | Describe the checks, the owner's settings and the emergency procedure in CONTRIBUTING.md. | FR-010 is met; the pull request is merged into `develop`. | Developer |
| 5. Protect `develop` | Turn on the ruleset for `develop`, with the four checks required. | A failed check blocks the merge and a direct push is refused (user story 3). | Owner |
| 6. Protect `main` | Refuse direct and force pushes right away. Require the four checks once the first release has brought the new workflow to `main`. | The same holds for `main`. | Owner |

**Update (2026-12-27, after planning)**: The owner has already created the rulesets for `develop` and `main`, without required checks, and limited the merge methods. What remains of stages 5 and 6 is requiring the four checks.

**The order matters in two places**:

- The checks become required only after they work. A required check that never reports blocks every merge.
- On `main`, the checks become required only after the next release. A hotfix branch starts from `main` and would still carry the old workflow, whose checks have other names, so its pull request could never be merged.

## Technical Context

**Language/Version**: GitHub Actions workflow (YAML); Python 3.14 inside the devcontainer

**Primary Dependencies**: The Docker actions the workflow already uses (`setup-buildx`, `login`, `metadata`, `build-push`); no new ones

**Storage**: N/A (GitHub's build cache only)

**Testing**: `uv run pytest -q` and `uv run pre-commit run --all-files`, run in the devcontainer image. The workflow itself is validated with real pull requests ([quickstart.md](quickstart.md)).

**Target Platform**: GitHub-hosted Linux runners

**Project Type**: CI configuration and contributor documentation for a web service

**Performance Goals**: Results within 10 minutes (SC-004). Not measured on GitHub yet; stage 3 does this.

**Constraints**: Pull requests get no publishing rights (FR-005). The checks don't contact Kleinanzeigen (FR-007).

**Scale/Scope**: 1 workflow changed, 1 small shared action added, 1 test file and the pre-commit configuration corrected, 1 document updated; no application code

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against constitution v1.2.0.

| Principle | Status | How the plan meets it |
|---|---|---|
| I. Test-First | Justified deviation | The two corrections in `tests/test_extract_ads_astro.py` (R9) start with a failing test, which also covers FR-007. The other requirements are proven with deliberately broken pull requests instead of pytest tests; see Complexity Tracking. |
| II. Clean Code | Pass | One job per check, with a name that says what it checks. |
| III. SOLID | Pass | Checking and publishing become separate jobs. |
| IV. DRY | Pass | The devcontainer build is defined once and used by three jobs. Versions stay in `.devcontainer/` and `.python-version`; the workflow no longer names a Python version. |
| V. YAGNI | Pass | No new third-party actions, no pre-built devcontainer image in a registry. |
| VI. Devcontainer | Pass | Meets the rule that CI builds the devcontainer and runs the checks inside it, which is broken today. |
| VII. Faithful to Kleinanzeigen | Not affected | The live tests stay a manual step. |
| VIII. GitFlow | Pass | Adds the branch protection the principle requires. Merge commits stay allowed and no linear history is required. |

**Post-design re-check**: pass, with the deviation recorded under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/004-ci-for-develop/
├── spec.md
├── plan.md               # this file
├── research.md           # findings and decisions R1–R10
├── quickstart.md         # how to prove that it works
├── contracts/
│   └── checks.md         # check names, triggers and protection settings
├── checklists/
│   └── requirements.md
└── tasks.md              # created by /speckit-tasks
```

There is no `data-model.md`, because the feature has no data.

### Source Code (repository root)

```text
.github/
├── workflows/
│   └── ci.yml                    # triggers, four checks, separate publish job
└── actions/
    └── build-devcontainer/
        └── action.yml            # NEW: builds the devcontainer image; used by three jobs
tests/
└── test_extract_ads_astro.py     # block outside requests; fail instead of skip without a browser
.pre-commit-config.yaml           # check that JSON files are valid
CONTRIBUTING.md                   # checks, owner settings, emergency procedure
```

**Structure Decision**: Keep the single workflow file. Publishing has to wait for the checks (FR-006), which is simplest within one workflow.

## Risks

| Risk | How the plan handles it |
|---|---|
| Running on pushes to `develop` would publish an image, because today's rule is "publish unless it's a pull request". | `publish` runs only for `main` and version tags (R5). |
| The workflow has never run in this fork, and the reason isn't fully explained (R1). | The pull request for this feature is the first real test. The checks become required only after it has worked. |
| Two image builds take longer than 10 minutes. | The jobs run in parallel and use a cache (R4). If a run is still too slow, stage 3 shows which part to improve. |
| The runner's user can't write to the mounted repository inside the container. | Build the image with the runner's user ID, which the Dockerfile already supports (R3). |
| Upstream changes its own `ci.yml`, and a sync reports a conflict or brings back the old jobs. | CONTRIBUTING.md says to keep our version and only carry over useful changes, such as newer tool versions. |
| A mistake in `devcontainer.json` goes unnoticed, because the check only builds the Dockerfile. | Lint checks that the file is valid JSON (R10). A valid file with a wrong setting is still only noticed when someone opens the container. |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| No named pytest test per requirement, except FR-007 (Principle I) | The behaviour lives in GitHub: triggers, check results, blocked merges. Offline tests can't observe it. Each requirement is mapped to a scenario in quickstart.md. | A test that reads `ci.yml` would only repeat the file's content. It would pass even if GitHub never started a run. |
