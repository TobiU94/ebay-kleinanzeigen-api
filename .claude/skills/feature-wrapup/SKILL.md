---
name: feature-wrapup
description: Close a fully implemented feature (specs/NNN-*) or bug fix for good. Checks that tasks, spec status, docs, code comments, CLAUDE.md, tests, governance records and, if released, the release are up to date, reports every stale item with evidence, fixes them in one docs PR after approval, and removes the feature's merged branches locally and on origin.
user-invocable: true
disable-model-invocation: true
---

# Feature wrap-up

Run this once a feature is merged into `develop`. It finds what the feature left out of date, so no
stale comment, status or doc survives the feature. It **reports first and changes nothing** until
the owner approves the fixes.

## User Input

```text
$ARGUMENTS
```

The input names the feature: a spec number or directory (`001`, `specs/001-search-category-filter`),
or the pull request or branch of a bug fix. With no input, ask which feature; don't guess from the
current branch. A bug fix has no spec directory: skip section A and use the pull request and the reports in
`.specify/bugs/<slug>/` instead.

The owner may approve parts in advance ("open a docs PR if something shows up"). That covers only
what they named. Deleting branches always needs approval of the concrete list.

## Ground rules

- **Report, then ask, then act.** Phases 1–3 are read-only. Edits, pull requests and branch
  deletions happen only in phase 4.
- **Owner's untracked work is off limits:** `TODO` in the repository root and local stashes. Report
  findings that concern them; edit or commit them only if asked.
- **CRLF noise:** never stage files whose diff is only line endings; check with
  `git diff --ignore-cr-at-eol`.
- **Evidence over memory:** every "done" claim in the report cites a pull request, commit, tasks.md
  entry, CI run or command output. Say what wasn't checked.
- **Never merge pull requests, never push to `develop` or `main`.** Open the pull request and report.
- **Fork:** pull requests target `develop` in the repository `origin` points to, never the upstream
  `DanielWTE/ebay-kleinanzeigen-api`. `gh` may pick upstream by default, so always pass
  `--repo <owner>/<repo>` and `--base develop`.
- **Temporary files** (clones, saved pages, logs) go outside the repository.

### Without `gh`

If `gh` isn't installed or logged in, read pull requests from the public API
(`https://api.github.com/repos/<owner>/<repo>/pulls?state=all&per_page=100`). Don't take tokens from
git's credential store to work around it. To open a pull request, push the branch and give the owner
the link `https://github.com/<owner>/<repo>/compare/develop...<branch>` with title and description.

## Phase 1: establish the feature's footprint

1. `git fetch --prune --tags origin`. Read the feature as it is on `origin/develop`, not in a stale
   working tree.
2. Read `specs/NNN-*/`: `spec.md`, `plan.md`, `tasks.md`, `quickstart.md`, `research.md`,
   `data-model.md`, `contracts/`, `checklists/`.
3. Find the feature's pull requests by branch name (`feature/<NNN>-*`) and title. A feature can have
   several, for example one for the spec and one for the code. Record number, state, base, head
   branch, head SHA, merge commit, and whether it was squashed or merged.
4. Determine the phase: merged into `develop` only, or released (a `vX.Y.Z` tag contains the merge
   commit: `git tag --contains <sha>`).
5. Changed files: the union of the pull requests' files. This is the scope for the code checks.

## Phase 2: checks

Each check yields `pass`, `finding` (with file:line and the proposed fix) or `not checked` (with the
reason).

### A. Spec Kit artifacts

- A1. `tasks.md`: no `- [ ]` left. Every "open", "not run" or "pending" note is resolved, or listed
  as an explicit carry-over to a new spec.
- A2. Live checks are recorded in `research.md` with date, URLs and counts (constitution VII), and
  every quickstart step has a result there or is covered by a named test.
- A3. `checklists/*.md`: all items checked, or the unchecked ones justified.
- A4. The `**Status**` line in `spec.md` matches the phase:
  `Implemented (PR #a, PR #b; merged YYYY-MM-DD)` or `Released in vX.Y.Z (PRs #a, #b; YYYY-MM-DD)`.
- A5. Deferred stories and requirements say so and name the reason. Assumptions that were to be
  verified are confirmed, with a pointer to the evidence, or listed as still open. Plans and research
  describe the state at planning time: don't rewrite them, except for a short outcome note where a
  decision changed.
- A6. Other specs that depend on this one, or are blocked by it, still describe the relation
  correctly. Specs can sit on unmerged branches; check those too and report, don't edit.

### B. Stale markers in code and comments

Search **comments and docstrings, whole words**, in the feature's changed files:

- B1. State words: `not yet`, `until then`, `pending`, `temporary`, `placeholder`, `for now`,
  `will be`, `TODO`, `FIXME`, `XXX`, `HACK`. A test stub called "stub" is fine.
- B2. References into the feature's past: task IDs (`T0NN`), "PR N", "replaced in …". Each must still
  be true, or be reworded to the final state.
- B3. No temporary scaffolding, commented-out code or code the application never loads
  (constitution II); nothing references removed names.
- B4. **Outdated claims elsewhere:** search the whole repository, not only the changed files, for
  statements the feature made wrong, such as "not supported", "cannot … yet", "only understands".
  Include docstrings and `description=` texts, because they appear in `/docs`.

### C. Project docs

- C1. **CLAUDE.md**: the code map lists new or moved modules and says where the next similar change
  goes; commands and the Kleinanzeigen notes still hold.
- C2. **README**: parameters, defaults, limits and error behaviour match the routers and
  `schemas.py`; examples work; limitations are described; there is a changelog entry for changed
  requests or responses.
- C3. JSON samples in the README match the response models. Mind that `GET /inserate` returns
  `results` and `GET /inserate-detailed` returns `data`.
- C4. **CONTRIBUTING.md** and `tests/README.md`: still true if the feature changed the workflow, CI
  or how tests run.

### D. Tests and code hygiene

Run these on a fresh clone of `origin/develop` inside the devcontainer. On a Windows drive every
file looks executable, and Ruff reports EXE002 for all of them.

- D1. `uv run pytest -q` passes; record the count. No new skips or `xfail` without a reason.
- D2. `uv run pre-commit run --all-files` passes.
- D3. Every requirement (FR-xxx) that isn't deferred has a named offline test (constitution I).
- D4. If URLs, selectors or parsing changed: the feature's `integration` tests pass against a
  running API. Rely on a recorded run if nothing changed since. Run live tests one after another
  with their pauses, never in parallel, and stop the API afterwards.
- D5. No build output, logs, saved pages or secrets are tracked
  (`git ls-files -ci --exclude-standard`; search the feature's diff for tokens, passwords and email
  addresses).

### E. Governance and follow-ups

- E1. Exceptions in the plan's Complexity Tracking match what was built. Rules the feature broke or
  showed to be impractical are named, so the owner can decide on an amendment (propose
  `/speckit-constitution`; don't amend here).
- E2. CI ran for the pull requests, as the constitution requires. If not, say so and name the
  workflow trigger.
- E3. `TODO`: name entries the feature closes or changes (edit only if asked).
- E4. Problems found during the feature but left out of it are recorded somewhere that lasts: a spec,
  `research.md`, or an issue. A chat message doesn't count.

### F. Release (only if released)

- F1. The tag `vX.Y.Z` is on `main` and the `CI` workflow for it succeeded.
- F2. The back-merge into `develop` is done: `git log origin/develop..origin/main` is empty.
- F3. The changelog in the README covers the feature.

### G. Branches and open work

- G1. No open pull requests of the feature.
- G2. Candidates to delete: the head branches of the feature's pull requests, local and on origin,
  **only if** the pull request is merged **and** either the branch tip is contained in
  `origin/develop` (`git merge-base --is-ancestor <tip> origin/develop`), or it was squash-merged and
  the branch tip equals the pull request's head SHA, so no later commits are lost.
- G3. Never candidates: `main`, `develop`, the current branch, branches of other features or with
  open pull requests, branches with commits that are in no merged pull request, and anything a stash
  refers to. List them as "kept" with the reason. Leftovers of other merged pull requests may be
  offered separately if they pass G2.
- G4. Local branches with unmerged commits and no copy on origin: name them, because they aren't
  backed up.
- G5. `.specify/feature.json` (ignored by git) still points to the finished feature: name it, so the
  next Spec Kit command doesn't work on the wrong spec.

## Phase 3: report

One table per section A–G: check, result, evidence, proposed fix. Combine checks that passed into one
row. Then:

- **Fixes for the docs PR:** the edits, file by file.
- **Branches to delete:** local and remote, each with the pull request and why it's safe.
- **For the owner:** E items and decisions only the owner can make.
- **Not checked:** with reasons.

Ask the owner to approve the fixes and the branch list. They may drop items.

## Phase 4: act (after approval)

1. Create `feature/<NNN>-wrapup` from an up-to-date `develop`.
2. Apply the approved fixes in small Conventional Commits. Use `docs:` for texts, including
   docstrings and `description=` texts. Anything that changes behaviour doesn't belong here: it needs
   its own branch, a test first, and usually a spec.
3. Run D1 and D2 on a clone of the committed branch, then push and open the pull request to
   `develop`. Report it; don't merge. It is squash-merged like every `feature/*` branch.
4. Delete the approved branches: `git branch -d` locally, `git push origin --delete <branch>` on
   origin. `git branch -d` refuses squash-merged branches; use `-D` only for branches the owner
   approved for it by name. Report each.
5. After the owner has merged the wrap-up pull request, offer to delete its branch the same way.

## Output

The phase 3 report, then after phase 4: the pull request link, the deleted branches, and what is left
for the owner.
