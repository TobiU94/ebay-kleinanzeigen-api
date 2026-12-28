# Bug Verification: Search by URL returns missing or unrelated listings after page 1

- **Slug**: by-url-missing-pages
- **Tested**: 2026-12-28
- **Assessment**: ./assessment.md
- **Fix**: ./fix.md
- **Result**: verified

## Summary

None of the three cases from the assessment reproduces any more, checked through the real API on the live site. No regressions were found. Five live tests still fail because they expect 25 listings per page, while the website now shows 27; that isn't caused by the fix.

## Checks Performed

All checks ran on a fresh clone at commit `e5a0aa8`; the live tests also ran on the old code (`79e3737`).

| Check | Command / Action | Result | Notes |
|-------|------------------|--------|-------|
| Reproduction (post-fix) | `POST /inserate-by-url`, live | pass | See below |
| New tests | `uv run pytest -q tests/test_inject_page.py` | pass | 48 passed |
| Regression suite | `uv run pytest -q` | pass | 213 passed, 55 live tests deselected |
| Lint | `uv run pre-commit run --all-files` | pass | |
| Live tests of the endpoint | `tests/test_inserate_by_url_live.py` | 13 passed, 5 failed | Old code: 12 passed, 6 failed. See below |

## Output Excerpts

Reproduction, live:

| URL | `max_pages` | Before the fix | With the fix |
|---|---|---|---|
| `/s-pcs/gaming-pc/k0c228` | 2 | 27 listings | 54 listings, 53 with a matching title |
| `/s-weilburg/gaming-pc/k0l14447r200` | 2 | 54 listings, the last ones unrelated | 54 listings, 53 with a matching title |
| `/s-seite:2/gaming-pc/k0` | 1 | no listings (website request only) | 27 listings, all with a matching title |

"Matching" means that the title contains a word such as "gaming", "PC" or "RTX".

Live tests, with the README's example URL:

| Pages requested | Listings before | Listings with the fix | The tests expect |
|---|---|---|---|
| 1 | 27 | 27 | exactly 25 |
| 2 | 27 | 53 | more than for 1 page, at most 50 |
| 3 | 27 | 80 | at most 75 |
| 4 | 27 | 106 | at most 100 |

The five failures are these four limits and `test_past_cutoff_does_not_filter` (27 instead of 25). The three tests that failed because only one page was loaded (`test_two_pages_metrics`, `test_three_pages_metrics`, `test_four_pages_metrics`) now pass.

## Residual Risks

- The placement follows the 11 kinds of URL that were checked. A kind that the website treats differently would still go wrong without an error.
- The live tests of this endpoint stay red until their limits are updated, so they could hide a new problem.

## Recommendation

Close the bug once the fix is merged: verified end to end on the live site. Update the limits in `tests/test_inserate_by_url_live.py` separately.
