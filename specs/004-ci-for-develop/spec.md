# Feature Specification: Automatic Checks for Pull Requests to develop

**Feature Branch**: `feature/004-ci-for-develop`

**Created**: 2026-12-27

**Status**: Draft, to be followed up later. Unrelated to features 001 and 003; nothing depends on it.

**Input**: User description: "Make CI check pull requests to develop. Publishing the Docker image stays limited to main and version tags. Check whether CI runs inside the devcontainer as the constitution requires. Documentation only for now, to be followed up later."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See whether a pull request is safe to merge (Priority: P1)

The owner opens a pull request into `develop`. Today it shows no checks at all, so they have to trust that whoever made the change ran the tests. With this feature, the tests, the lint checks and the build of the development environment run by themselves, and the pull request shows whether they passed.

**Why this priority**: Every feature goes through `develop`. Pull requests #10, #11 and #12 were merged without any automatic check, although the [constitution](../../.specify/memory/constitution.md) requires them.

**Independent Test**: Open one pull request into `develop` with a failing test and one without. The first shows a failed check, the second only passed ones.

**Acceptance Scenarios**:

1. **Given** a pull request into `develop`, **When** it is opened or gets new commits, **Then** the checks start without anyone doing anything, and their results appear on the pull request.
2. **Given** a change that breaks a test or a lint rule, **When** the checks have run, **Then** the pull request shows which check failed and why.
3. **Given** a pull request into `main`, **When** it is opened, **Then** the same checks run.

---

### User Story 2 - Get the same result everywhere (Priority: P2)

A contributor runs the tests in the development container and they pass. The automatic checks use the same container, so they come to the same result. Today they would use a separately assembled environment, which can differ in versions and system packages.

**Why this priority**: The constitution defines "tests pass" as "tests pass in the devcontainer". The checks are already useful without this, but can disagree with a contributor's own run.

**Independent Test**: Break the definition of the development container in a pull request and check that this alone makes the checks fail.

**Acceptance Scenarios**:

1. **Given** any pull request, **When** the checks run, **Then** tests and lint run in the environment defined in `.devcontainer/`.
2. **Given** a change after which the development container no longer builds, **When** the checks run, **Then** they fail.

---

### User Story 3 - Can't merge a broken change by accident (Priority: P2)

The owner is about to merge, but a check has failed or is still running. The merge is blocked until all checks have passed. Direct pushes to `develop` and `main` are refused.

**Why this priority**: Without this, the checks are only a hint. The constitution requires both branches to be protected; neither is today.

**Independent Test**: Try to merge a pull request with a failed check, and to push a commit directly to `develop`. Both are refused.

**Acceptance Scenarios**:

1. **Given** a pull request with a failed or unfinished check, **When** someone tries to merge it, **Then** the merge is refused.
2. **Given** a commit that isn't part of a pull request, **When** someone pushes it to `develop` or `main`, **Then** the push is refused.
3. **Given** a synchronisation with the upstream repository or a back-merge of a release, **When** its checks have passed, **Then** it can be merged with a merge commit.

---

### Edge Cases

- **Automatic checks are switched off for the repository**: No run has ever taken place in this fork. GitHub can disable them for forks until the owner allows them, so changing the configuration alone may have no effect.
- **Pull requests from other people's forks**: The checks run without access to anything that allows publishing.
- **New commits while checks are running**: Only the result for the latest commit counts.
- **Kleinanzeigen can't be reached**: The checks don't use the live website, so this has no effect on them.
- **Changes to documentation only**: The checks run as well, because a skipped required check could block the merge.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every pull request into `develop` or `main` MUST automatically run the offline tests, the lint checks and the build of the development container.
- **FR-002**: The checks MUST run again for every new commit in the pull request.
- **FR-003**: Each result MUST be visible on the pull request, with enough detail to find the cause of a failure.
- **FR-004**: Tests and lint MUST run inside the environment defined in `.devcontainer/`.
- **FR-005**: The production image MUST still be published only for `main` and version tags. A pull request MUST NOT publish anything.
- **FR-006**: The production image MUST only be published after all checks have passed.
- **FR-007**: The checks MUST NOT contact Kleinanzeigen. The live tests stay a manual step.
- **FR-008**: Merging into `develop` or `main` MUST be blocked while a required check is failing or unfinished, and direct pushes and force-pushes to both MUST be refused.
- **FR-009**: The protection MUST still allow merge commits, because releases and upstream synchronisations need them.
- **FR-010**: The contributor guide MUST describe which checks run when, and which repository settings the owner has to make by hand.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of pull requests into `develop` and `main` show the results of all three checks before they are merged.
- **SC-002**: A pull request with a deliberately broken test, one with a lint error and one with a broken development container are each reported as failed.
- **SC-003**: The same commit gets the same result in the automatic checks and in the development container on a contributor's computer.
- **SC-004**: Results are available within 10 minutes of a push.
- **SC-005**: No image is published from a pull request.

## Assumptions

- **Current state (checked on 2026-12-27)**:
  - The checks are configured only for pushes and pull requests to `main`, and for version tags.
  - GitHub reports 0 runs for this repository. Why is not yet confirmed; the most likely reason is that automatic runs aren't enabled for the fork, or that nothing has been pushed to `main` since the fork was made.
  - Tests and lint run in a separately assembled environment, not in the development container, which is never built.
  - Neither `main` nor `develop` is protected.
- **The owner makes the settings**: Enabling automatic runs and protecting branches are settings on GitHub that only the owner can change. This feature describes them.
- **Normally no spec would be needed**: The constitution exempts CI changes. This one exists so the topic isn't forgotten and can be picked up later.
- **Out of scope**: running the live tests automatically, automatic releases, and changes to the API.
