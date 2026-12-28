# Bug Fix: The browser pool locks up when more than 20 pages load at once

- **Slug**: browser-pool-deadlock
- **Fixed**: 2026-12-28
- **Assessment**: ./assessment.md
- **Status**: applied

## Summary

A semaphore with one slot per allowed context replaces the lock in `OptimizedPlaywrightManager`. Callers wait for a slot without holding anything that `release_context` needs, so a returned context always reaches the next caller.

## Changes

| File | Change | Notes |
|------|--------|-------|
| `utils/browser.py` | modified | `_context_slots` replaces `_context_lock`; `get_context` and `release_context` give the slot back after errors and cancellations too |
| `scrapers/category_overview.py` | modified | Docstring only: the reason for the cleanup time limit no longer names this bug |
| `tests/test_browser_pool.py` | added | Six offline tests with a stub in place of the browser |
| `README.md` | modified | Changelog entry under "Unreleased" |

## Tests Added or Updated

All in `tests/test_browser_pool.py`:

- `test_caller_waits_for_a_context_until_one_is_released`: the bug itself
- `test_more_callers_than_contexts_all_finish_within_the_limit`: 20 callers share 3 contexts, and never more than 3 are in use
- `test_failed_context_creation_does_not_use_up_a_context`
- `test_failed_cleanup_does_not_use_up_a_context`
- `test_cancelled_caller_does_not_use_up_a_context`
- `test_context_released_twice_is_not_shared`: releasing twice doesn't create an extra slot

The first two fail on the old code. The other four pass there too; they protect the new design.

## Local Verification

- `uv run pytest -q tests/test_browser_pool.py`: 2 failed, 4 passed on the old code; 6 passed with the fix
- Whole offline suite: 163 passed. Lint on a fresh clone: passed
- Real Chromium with local pages and the settings from `main.py`: 21 and 45 page loads at once all finish, and a later request works. Before the fix, 0 of 21 finished

## Deviations from Assessment

- One test was added that the assessment doesn't list (releasing a context twice), because a semaphore, unlike the lock, could count a slot twice.

## Follow-ups

- Assess the separate finding in the assessment, suggested slug `multi-page-search-hang`: a multi-page search hangs if it starts while 10 detail pages are loading.
