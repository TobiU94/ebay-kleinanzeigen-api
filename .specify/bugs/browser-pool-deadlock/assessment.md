# Bug Assessment: The browser pool locks up when more than 20 pages load at once

- **Slug**: browser-pool-deadlock
- **Created**: 2026-12-28
- **Source**: pasted text
- **Verdict**: valid
- **Severity**: high

## Report (verbatim or summarized)

> The API hangs until a restart when more than 20 Kleinanzeigen pages load at the same time (OptimizedPlaywrightManager in utils/browser.py)

First noticed while planning feature 003, see the risks in `specs/003-list-categories/plan.md` and R2 in its `research.md`.

## Symptom

When a 21st page load starts while 20 are running, none of the 21 finishes, and neither does any later request that needs the browser. There is no error and no log entry. Expected: the 21st waits until one of the others is done, then runs.

`/docs`, `GET /` and `GET /categories` with a current list still answer, so the API looks healthy.

## Reproduction

1. Create `OptimizedPlaywrightManager(max_contexts=20, max_concurrent=10)`, as `main.py` does.
2. Start 21 tasks at once that each call `get_context`, load a page and call `release_context`.
3. Wait, then start one more.

Results on 2026-12-28 with real Chromium and local pages:

| Page loads at once | Finished | A later request works | Lock held at the end |
|---|---|---|---|
| 20 | 20 | yes | no |
| 21 | 0 | no | yes |

It also happens with `max_contexts=1` and two callers, which is enough for a fast test without a browser.

**When this happens in practice**: a search loads up to 8 pages at once, and detail pages are limited to 10 across all requests (`execute_with_semaphore`). It therefore takes, for example, three searches with 9 or more pages each, two of them plus a detailed search, or more than 20 small searches at the same time. One request at a time never triggers it. It hasn't been observed in real use so far.

## Suspected Code Paths

- `utils/browser.py:121` `get_context()`: waits for a free context and calls itself while holding `_context_lock`
- `utils/browser.py:141` `release_context()`: needs the same lock to give a context back
- Callers that hang as a result: `scrapers/inserate_ultra_optimized.py:478`, `scrapers/inserat.py:214` and `scrapers/category_overview.py:74`. Only the last one has time limits.

## Root Cause Hypothesis

Confidence: high (reproduced, and the lock is held at the end). When all contexts are in use, `get_context` sleeps 0.1 s and then calls itself, all inside `async with self._context_lock`. An `asyncio.Lock` can't be taken twice by the same task, so the inner call waits for a lock that only the outer call could release. `release_context` waits for that lock too, so no context ever becomes free. Only cancelling the waiting task resolves it, and nothing cancels it in a search. The code has been like this since commit `4c73880` (2025-07-29), which came from upstream.

## Proposed Remediation

**Preferred**: replace `_context_lock` with a semaphore that has one slot per allowed context (`asyncio.Semaphore(max_contexts)`). `get_context` takes a slot first, waiting without holding anything others need, and then reuses or creates a context. `release_context` gives the slot back in a `finally`, so that a failed cleanup doesn't cost a slot. If creating a context fails or is cancelled, `get_context` gives the slot back too. A lock is no longer needed, because the lists only change between two `await`s. The recursion and the 0.1 s polling go away, and callers are served in the order they arrive.

This also removes a smaller problem: today a slow context creation holds up every release (measured: a release waited 1.0 s for a creation that took 1 s).

**Alternatives**:
- Keep the lock and move the waiting outside of it, in a loop. A smaller change, but it keeps the polling, serves callers in random order, and context creation still blocks releases.
- Limit all page loads with the existing `_semaphore` (10). It avoids the state instead of fixing it, and slows down searches.

**Files likely to change**:
- `utils/browser.py`
- `tests/test_browser_pool.py` (new)
- `README.md` (changelog)

**Tests to add or update** (offline, with a stub in place of the browser, written first):
- With all contexts in use, another `get_context` waits and gets the context once one is released. This reproduces the bug.
- More callers than contexts all finish, and never more than `max_contexts` are in use at once.
- A slot isn't lost when creating a context fails, when cleaning one up fails, or when a waiting caller is cancelled.
- The existing tests in `tests/test_browser_resource_blocking.py` and `tests/test_category_overview.py` still pass.

## Risks & Considerations

- Every endpoint that uses the browser depends on this class. The names and return values of its methods must stay the same.
- After the fix, more than 20 page loads wait for their turn. Under constant overload, requests become slow instead of failing. A limit for waiting would be a new behaviour and needs a spec.
- The separate cleanup time limit in `scrapers/category_overview.py` stays useful, because closing a page can also hang. Its comment names this bug as the reason and has to be updated.

## Open Questions

None that block the fix.

## Separate finding: multi-page searches can hang for another reason

Not part of this bug and not fixed with it; it needs its own assessment.

`UltraOptimizedScraper.__init__` (`scrapers/inserate_ultra_optimized.py:196` and `:199`) uses `browser_manager._semaphore._value` as its limit for parallel pages. That is the number of slots that are **free at that moment**, not the configured 10. If 10 detail pages are loading when a search starts, the limit is 0, and the search waits forever for pages 2 and up, even after the detail pages are done.

Reproduced on 2026-12-28 with stubbed page loads:

| Detail pages loading | Search | Result |
|---|---|---|
| 9 | 3 pages | finishes |
| 10 | 1 page | finishes |
| 10 | 3 pages | hangs forever |

Only that one request hangs; the rest of the API keeps working. But it takes much less to trigger: two `GET /inserate-detailed` requests with the default settings can load 10 detail pages at once. With fewer free slots than 10, a search is also slower than intended.
