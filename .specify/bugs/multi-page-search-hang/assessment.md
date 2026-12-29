# Bug Assessment: A multi-page search hangs if it starts while detail pages use all slots

- **Slug**: multi-page-search-hang
- **Created**: 2026-12-28
- **Source**: pasted text
- **Verdict**: valid
- **Severity**: high

## Report (verbatim or summarized)

> A search over several pages hangs forever if it starts while 10 detail pages are loading (scrapers/inserate_ultra_optimized.py uses browser_manager._semaphore._value as its limit)

Found while assessing [browser-pool-deadlock](../browser-pool-deadlock/assessment.md). It is a separate cause and still occurs with that fix in place.

## Symptom

A search with two or more pages that starts while 10 detail pages are loading never answers, not even after the detail pages are done. There is no error. Expected: it answers a little later than usual at most.

**Severity**: high, because a client waits forever without an error and default settings are enough to trigger it. It isn't critical: only that request hangs, and other requests keep working.

## Reproduction

1. Start the API.
2. Send two `GET /inserate-detailed` requests at once. With the default `max_concurrent_details=5`, they load 10 detail pages at a time.
3. While these are loading, send `GET /inserate` with `page_count=3`.

Results on 2026-12-28 at commit `767de30`, through the real app and Chromium, with all Kleinanzeigen pages answered locally:

| Detailed searches running | Free slots | Search | Result |
|---|---|---|---|
| 0 | 10 | 9 pages | 8.0 s |
| 1 | 5 | 9 pages | 9.2 s |
| 2 | 0 | 1 page | 1.8 s |
| 2 | 0 | 3 pages | no answer after 20 s, nor 8 s after all slots were free again |

A one-page search afterwards works in every case.

**Also affected**: `GET /inserate-detailed` with `page_count` above 1, because it uses the same search. **Not affected**: one-page searches, and `POST /inserate-by-url`, which loads its pages one after another without this limit. Detail pages from `POST /inserate/batch` and `GET /inserat/{id}` take slots too.

## Suspected Code Paths

- `scrapers/inserate_ultra_optimized.py:196`: takes `browser_manager._semaphore._value` as the limit for parallel pages
- `scrapers/inserate_ultra_optimized.py:694`: loads page 2 and up through `gather_with_limit`, which waits for that limit
- `utils/asyncio_optimizations.py:47`: `asyncio.Semaphore(max_concurrent)`; with 0, nobody ever gets in
- `utils/browser.py:160` `execute_with_semaphore()`: detail pages take slots from the shared semaphore

## Root Cause Hypothesis

Confidence: high (reproduced, with control cases). `Semaphore._value` is the number of slots that are free at that moment, not the configured limit of 10. Each search creates its own semaphore from this number and keeps it for its whole duration. If no slot is free at the start, its limit is 0 for good, and `gather_with_limit` waits forever. The first page is loaded without the limit, so one-page searches work. The code dates from commit `4c73880` (2025-07-29), which came from upstream.

With 1 to 7 free slots, a search doesn't hang, but loads fewer pages in parallel than intended.

## Proposed Remediation

**Preferred**: `OptimizedPlaywrightManager` keeps its configured limit in a public attribute, `max_concurrent`, and the scraper uses that instead of the private counter. The limit is then always 10, no matter what else is running.

The same wrong value is also passed to `MemoryOptimizedProcessor` (line 199). The scraper creates this object but never processes anything with it. It is removed from the scraper instead of being corrected, as the constitution (II) demands for unused code that a change touches.

**Alternatives**:
- `max(1, _semaphore._value)`: the smallest change and no more hang, but the limit would still depend on chance and searches would be slow under load.
- No limit in the scraper, because it never loads more than 8 pages at once anyway. Simple, but it removes a safeguard if the batch size changes.

**Files likely to change**:
- `utils/browser.py`
- `scrapers/inserate_ultra_optimized.py`
- `tests/conftest.py` (the stub needs the new attribute)
- a test file for the search, for example `tests/test_search_concurrency.py` (new)
- `README.md` (changelog)

**Tests to add or update** (offline, written first):
- A three-page search finishes and returns all pages when every slot of the shared semaphore is taken. This reproduces the bug.
- A search loads its pages in parallel even though only one slot is free.
- The existing search tests still pass.

## Risks & Considerations

- During detailed searches, searches load up to 8 pages in parallel again, so there is slightly more load on Kleinanzeigen at such moments. That is what already happens when nothing else is running.
- More pages at once make it likelier that all 20 browser contexts are in use. That is safe since the fix of `browser-pool-deadlock`: further pages wait for their turn.
- Without `MemoryOptimizedProcessor`, the scraper's `cleanup` still cancels its tasks and runs the garbage collection.

## Open Questions

None that block the fix.
