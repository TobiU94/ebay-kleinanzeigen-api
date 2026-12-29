# Research: Automatic Checks for Pull Requests to develop

Repository state read from the GitHub API on 2026-12-27.

## R1. Why has CI never run?

**Findings**:

- Actions is enabled for the repository, and the workflow is registered as active. The spec's suspicion that automatic runs are switched off is not confirmed.
- All 13 pull requests so far went into `develop`. The workflow only reacts to `main` and version tags, so none of them could start it.
- `main` received one push, on 2026-12-10 at 22:18:00 UTC. GitHub registered the workflow one second later, but there is no run. The cause is unknown; Actions may only have been enabled around that time.

**Decision**: Extend the triggers and treat this feature's own pull request as the proof. If no run starts, check the repository's Actions tab first.

## R2. How are the checks divided?

**Decision**: Four parallel jobs that don't wait for each other: `test`, `lint`, `devcontainer`, `production-image`.

**Rationale**: Each one shows up as its own result on the pull request (FR-003). Today `test` waits for `lint`, so a formatting error hides test failures. GitHub also counts a skipped job as passed for required checks, so a check that is skipped because another one failed looks fine when it never ran.

**Alternatives considered**: One job with several steps builds the devcontainer only once, but gives a single result for three checks. Passing the built image between jobs makes them wait and moves a large file around.

## R3. How do tests and lint run in the devcontainer?

**Decision**: Build `.devcontainer/Dockerfile` with the Docker action already in use, then start the image with the repository mounted. The build lives in one shared local action, used by `test`, `lint` and `devcontainer`.

**Rationale**: It's the same procedure CLAUDE.md describes for local use, and needs no new dependency. The container's user has ID 1000, while GitHub's runner is expected to use another one, so mounted files might not be writable. The Dockerfile already accepts `USER_UID`; the build passes in the runner's ID.

**Alternatives considered**: The `devcontainers/ci` action also evaluates `devcontainer.json`. That file adds only `uv sync --frozen`, which the image already contains, so the extra dependency isn't justified.

## R4. Can it finish within 10 minutes?

**Findings**: In the devcontainer on the development machine (24 cores), the offline tests took 13 seconds (86 passed) and lint took 21 seconds in a fresh clone, including the download of its tools. The image builds will therefore take most of the time. They couldn't be measured here, because Docker isn't available inside the devcontainer.

**Decision**: Run the jobs in parallel and cache the image layers, with a separate cache for each image. Only runs on `develop` and `main` write to the cache; pull requests just read it. Cancel a pull request's outdated run when a new commit arrives. Every other run gets its own concurrency group: in a shared group only one run can wait, and GitHub drops it when another one arrives. Measure the first run and a cached run in stage 3.

**Rationale**: A pull request can read the caches of its target branch and of the default branch, but not those of other pull requests. Writing a cache per pull request would use up the 10 GB limit without helping others.

**Measured on GitHub** (2026-12-28): Without any cache, the first run took 2 minutes and 13 seconds from start to finish, well within the target. `lint` was the slowest check at 2:06, because it also downloads its tools. The devcontainer build took 67 to 92 seconds, the production image 28 seconds. With the cache from `develop`, a pull request run took 1 minute and 16 seconds (#20).

## R5. How is publishing kept safe?

**Decision**: A separate `publish` job that needs all four checks and runs only for `main` and `v*.*.*` tags. Only this job may write packages and log in to the registry. `production-image` builds without publishing.

**Rationale**: Today the build publishes on every event that isn't a pull request. With `develop` added to the triggers, that rule would publish an image after every merge into `develop`, against FR-005.

## R6. How are the branches protected?

**Decision**: GitHub rulesets with an empty bypass list. The settings are in [contracts/checks.md](contracts/checks.md).

**Rationale**: An empty bypass list also covers the owner. A ruleset can require a pull request with zero approvals, and it can require checks without requiring an up-to-date branch. It can be switched off and on as a whole, which is the emergency procedure from the spec.

**Alternatives considered**: Classic branch protection can do this too, but has no single switch for turning a rule off without deleting it.

## R7. When can the checks become required?

**Decision**: On `develop` as soon as this feature is merged. On `main` only after the first release that contains the new workflow. Until then, `main` only refuses direct and force pushes.

**Rationale**: For a pull request, GitHub uses the workflow from the merged state of both branches. Open feature branches therefore get the new checks once `develop` has them. A hotfix into `main` would combine two old states and never report the new check names.

## R8. Outside contributors

**Finding**: The repository is already set to require approval for first-time contributors, which is what the spec asks for. The owner only has to leave it that way.

## R9. Are the offline tests really offline?

**Findings** (2026-12-27): Not quite. `tests/test_extract_ads_astro.py` opens a saved results page in Chromium, and the browser requests three images from `img.kleinanzeigen.de`. With Python's own network access blocked, all 86 offline tests pass without a single attempt to connect. The same file skips its tests if Chromium can't start, so `test` could pass without having tested the extraction.

**Decision**: The test's browser blocks every request, and a missing browser makes the tests fail.

**Alternatives considered**: Removing the image links from the saved page would solve only this case and make the copy less faithful. Failing only on GitHub would give different results in different places, against user story 2.

## R10. What about `devcontainer.json`?

**Decision**: Add the `check-json` hook from the pre-commit collection already in use. It finds syntax errors, but not wrong settings.

**Alternatives considered**: Starting the container with the official devcontainer tool finds more, but adds a dependency and time for a short file that rarely changes. The file can no longer contain comments; it has none today.

## R11. Do the checks work?

Checked on GitHub on 2026-12-28 with the scenarios from [quickstart.md](quickstart.md).

| Scenario | Pull request or commit | `lint` | `test` | `devcontainer` | `production-image` |
|---|---|---|---|---|---|
| 1. No mistake | #14 | passed | passed | passed | passed |
| 2. Failing test | #16 | passed | **failed** | passed | passed |
| 3. Unused import | #17 | **failed** | passed | passed | passed |
| 4. Broken devcontainer | #18 | **failed** | **failed** | **failed** | passed |
| 5. Broken production image | #15 | passed | passed | passed | **failed** |
| 9. After the merge into `develop` | `4a48361` | passed | passed | passed | passed |

- `publish` was skipped in every run, also after the merge into `develop`. That run took 2 minutes and 46 seconds, because it also filled the cache.
- Each log names the cause: the failing test, the import line, or the build step.
- **Same result as locally (SC-003)**: for commit `06b6f0f`, GitHub and the devcontainer both report 88 passed, 0 skipped and 50 deselected tests.
- The four pull requests with a mistake were closed without merging, and their branches deleted.

**Branch protection**, with the four checks required on `develop` and tested with the owner's account:

| Scenario | Attempt | Result |
|---|---|---|
| 6 | Merge #19 while its checks are running | Refused: "4 of 4 required status checks have not succeeded" |
| 6 | Merge #19 with a failed test, as squash and as merge commit | Refused both times: "Required status check "test" is failing" |
| 7 | Push an empty commit directly to `develop` | Refused: "Changes must be made through a pull request" |
| 8 | #20: checks passed, one commit behind `develop`, no approval | Ready to merge; squash and merge commit are allowed. Not merged |

#19 and #20 were closed without merging, and their branches deleted.

**Publishing** (scenario 10), checked with release v0.2.0 on 2026-12-28:

| Event | Last check finished (UTC) | `publish` started | Image tags |
|---|---|---|---|
| Merge into `main` (`85c96c6`) | 00:44:30 | 00:44:37 | `main`, `sha-85c96c6` |
| Tag `v0.2.0` | 00:47:31 | 00:47:37 | `0.2.0`, `0.2`, `latest`, `sha-85c96c6` |

The images are at `ghcr.io/tobiu94/ebay-kleinanzeigen-api` and can be downloaded without logging in. The four checks are now required on `main` too.

## Sources

- [Troubleshooting required status checks](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks) (R2)
- [Dependency caching reference](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching) (R4)
- [Available rules for rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets) (R6)
