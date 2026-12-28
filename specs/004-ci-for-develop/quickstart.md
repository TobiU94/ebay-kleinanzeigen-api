# Quickstart: Prove that the Checks Work

Check names, triggers and settings are in [contracts/checks.md](contracts/checks.md).

## Prerequisites

- This feature's pull request into `develop` is open.
- For scenarios 6 to 8, the ruleset for `develop` is active **and requires the four checks**. An active ruleset alone still lets a pull request with a failed check be merged.

Use throwaway branches for the broken examples, and close their pull requests without merging. Start them from this feature's branch until it's merged. For scenarios 2 to 5, one pull request per scenario can be open at the same time.

## Scenarios

| # | Do this | Expected | Covers |
|---|---|---|---|
| 1 | Open this feature's pull request, then push another commit. With the branch up to date with `develop`, run the tests on the same commit in the devcontainer | Four checks start by themselves both times and pass; `publish` doesn't run. GitHub and the devcontainer report the same numbers of passed, skipped and deselected tests | FR-001, FR-002, FR-004, FR-005, SC-003 |
| 2 | Make one test fail | `test` fails and its log names the test | FR-003, SC-002 |
| 3 | Add an unused import | `lint` fails and names the file; `test` still reports its own result | FR-003, SC-002 |
| 4 | Add a failing `RUN` line to `.devcontainer/Dockerfile` | `devcontainer` fails, and so do `test` and `lint` | FR-004, SC-002 |
| 5 | Add a failing `RUN` line to the root `Dockerfile` | Only `production-image` fails | FR-001, SC-002 |
| 6 | Try to merge a pull request with a failed check, as the owner | Refused, with no bypass offered | FR-008 |
| 7 | Push an empty commit directly to `develop` | Refused | FR-008 |
| 8 | Look at a passing pull request that is behind `develop` | It can be merged without an approval or an update; *Create a merge commit* is offered | FR-008, FR-009 |
| 9 | Look at the run on `develop` after this feature is merged | Four checks pass; no new image in the package registry | FR-002, FR-005 |
| 10 | Look at the run on `main` after the next release | The image is published only after all four checks passed | FR-005, FR-006 |

For scenario 7, only try the push after confirming that the ruleset is active; otherwise the commit lands on `develop`.

FR-007 is covered by an offline test in `tests/test_extract_ads_astro.py`.

FR-010 is checked by reading CONTRIBUTING.md: a contributor finds out which checks run when, and the owner finds every setting from the contract.

## Timing

Record how long these runs take in research.md, R4. The target is 10 minutes (SC-004).

- The first run, without a cache
- A pull request opened after the first run on `develop`, with a cache
