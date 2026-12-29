# Bug Fix: A multi-page search hangs if it starts while detail pages use all slots

- **Slug**: multi-page-search-hang
- **Fixed**: 2026-12-28
- **Assessment**: ./assessment.md
- **Status**: applied

## Summary

A search now takes the configured limit of the browser manager as its limit for parallel pages, instead of the number of slots that happen to be free when it starts. The limit can no longer be 0.

## Changes

| File | Change | Notes |
|------|--------|-------|
| `utils/browser.py` | modified | `OptimizedPlaywrightManager` keeps its limit in `max_concurrent` |
| `scrapers/inserate_ultra_optimized.py` | modified | Uses `max_concurrent`; the unused `MemoryOptimizedProcessor` object is removed |
| `tests/test_search_concurrency.py` | added | Two offline tests |
| `tests/conftest.py` | modified | The stub offers `max_concurrent` instead of a semaphore |
| `README.md` | modified | Changelog entry under "Unreleased" |

## Tests Added or Updated

- `tests/test_search_concurrency.py::test_multi_page_search_finishes_while_detail_pages_use_all_slots`: the bug itself
- `tests/test_search_concurrency.py::test_pages_load_in_parallel_with_only_one_slot_free`: other requests don't slow a search down

Both fail with a timeout on the old code.

## Local Verification

- `uv run pytest -q tests/test_search_concurrency.py`: 2 failed before the fix, 2 passed with it
- Whole offline suite: 165 passed. Lint on a fresh clone: passed

## Deviations from Assessment

None.

## Follow-ups

- The application no longer uses `MemoryOptimizedProcessor` in `utils/asyncio_optimizations.py`. Only `optimized_asyncio_context` in the same file still does, and nothing calls that. Both can be deleted in a separate cleanup.
