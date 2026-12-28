# Bug Verification: A multi-page search hangs if it starts while detail pages use all slots

- **Slug**: multi-page-search-hang
- **Tested**: 2026-12-28
- **Assessment**: ./assessment.md
- **Fix**: ./fix.md
- **Result**: verified

## Summary

The bug no longer reproduces: a 3-page search that starts while two detailed searches use all 10 slots now finishes. No regressions were found.

## Checks Performed

All checks ran on a fresh clone at commit `0424f38`.

| Check | Command / Action | Result | Notes |
|-------|------------------|--------|-------|
| Reproduction (post-fix) | Steps from the assessment, through the real app and Chromium, with all Kleinanzeigen pages answered locally | pass | See below |
| New tests | `uv run pytest -q tests/test_search_concurrency.py` | pass | 2 passed; both failed on the old code |
| Regression suite | `uv run pytest -q` | pass | 165 passed, 55 live tests deselected |
| Lint | `uv run pre-commit run --all-files` | pass | |
| Live requests to Kleinanzeigen | – | skipped | The fix changes no URLs, selectors or parsing |

## Output Excerpts

| Detailed searches running | Free slots | Search | Before the fix (`767de30`) | With the fix |
|---|---|---|---|---|
| 0 | 10 | 9 pages | finishes | finishes (3.6 s) |
| 1 | 5 | 9 pages | finishes | finishes (3.3 s) |
| 2 | 0 | 1 page | finishes | finishes (1.0 s) |
| **2** | **0** | **3 pages** | **no answer** | **finishes (2.1 s)** |
| 2 | 0 | 9 pages | not tested | finishes (3.3 s) |

A one-page search afterwards worked in every case. The times are not a benchmark: several of these runs shared the machine.

## Residual Risks

- The fix has not run against the live site.
- A search next to detailed searches loads up to 8 pages at once again, as a search on its own already did. Kleinanzeigen gets slightly more requests at such moments.

## Recommendation

Close the bug once the fix is merged: verified through the real app with local pages.
