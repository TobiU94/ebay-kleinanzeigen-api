# Contract: Checks and Branch Protection

The workflow and the GitHub settings are connected only by the check names. Renaming a job without updating the rulesets blocks every merge.

## Checks

| Check name | Passes when |
|---|---|
| `test` | `uv run pytest -q` passes in the devcontainer |
| `lint` | `uv run pre-commit run --all-files` passes in the devcontainer; this includes valid JSON in `devcontainer.json` |
| `devcontainer` | `.devcontainer/Dockerfile` builds |
| `production-image` | The root `Dockerfile` builds; nothing is published |

## When they run

| Event | Four checks | `publish` |
|---|---|---|
| Pull request into `develop` or `main` (opened or new commit) | Yes | No |
| Merge into `develop` | Yes | No |
| Merge into `main` | Yes | Yes, after all four passed |
| Version tag `v*.*.*` | Yes | Yes, after all four passed |

## Settings the owner makes

| Setting | `develop` | `main` |
|---|---|---|
| Require a pull request, 0 approvals | On | On |
| Block force pushes | On | On |
| Restrict deletions | On | On |
| Allowed merge methods | Squash (features) and merge commit (everything else) | Merge commit only |
| Require the four checks | On, once this feature is merged | On, after the first release with the new workflow |
| Require branches to be up to date | Off | Off |
| Require linear history | Off | Off |
| Bypass list | Empty | Empty |

Approval for running workflows from forks: first-time contributors. This is already set.

**In an emergency**: set the ruleset's enforcement to *Disabled*, merge, and set it back to *Active*.
