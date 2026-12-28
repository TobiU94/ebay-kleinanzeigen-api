# Bug Verification: The browser pool locks up when more than 20 pages load at once

- **Slug**: browser-pool-deadlock
- **Tested**: 2026-12-28
- **Assessment**: ./assessment.md
- **Fix**: ./fix.md
- **Result**: verified

## Summary

The bug no longer occurs, neither in the browser pool alone nor through the real API. The same check on the old code still shows it. No regressions were found.

## Checks Performed

All checks ran on a fresh clone of commit `d6c269c`.

| Check | Command / Action | Result | Notes |
|-------|------------------|--------|-------|
| Reproduction (post-fix), pool | 21 page loads at once with real Chromium, as in the assessment, then one more | pass | 21 of 21 finish, the later one works. Also with 45 |
| Reproduction (post-fix), API | 25 `GET /inserate` at once through the real app and Chromium, with a local server in place of Kleinanzeigen | pass | Fixed: 25 answered in 7.2 s, a later search works. Old code (`e946d20`): 0 answered in 25 s, a later search hangs |
| New / updated tests | `uv run pytest tests/test_browser_pool.py` | pass | 6 passed |
| Regression suite | `uv run pytest -q`, run in three parts | pass | 163 passed, 55 live tests deselected |
| Lint / type-check | `uv run pre-commit run --all-files` | pass | The project has no type checker |
| Live requests | One after another against kleinanzeigen.de | pass | See below |
| Overload against the live site | – | skipped | It would flood Kleinanzeigen; the local server covers it |

Live requests:

| Request | Result |
|---|---|
| `/inserate`, "Gaming PC" in category 228 | 27 listings, 1.7 s |
| `/inserate`, "fahrrad", 3 pages | 70 listings, 4.4 s |
| `/inserat/{id}` | active listing, 1.3 s |
| `/inserate-by-url`, 2 pages | answered, 27 listings, 5.2 s; see the unrelated finding |
| `/categories?refresh=true` | 164 categories, 0.7 s |
| `/inserate-detailed`, "Gaming PC" in category 228 | 27 listings, all with details, 14.7 s |

## Residual Risks

- Under constant overload, requests wait as long as it takes instead of failing. This is intended (see the assessment).
- The separate problem with multi-page searches (suggested slug `multi-page-search-hang`, see the assessment) still exists.

**Unrelated finding**: `POST /inserate-by-url` loses all pages after the first if the URL contains a search term. `inject_page` in `scrapers/inserate_by_url.py` puts the page number after the term (`/s-pcs/gaming-pc/seite:2/k0c228`), and Kleinanzeigen returns no listings for that. With the number before the term (`/s-pcs/seite:2/gaming-pc/k0c228`) it returns listings 26 to 50. This isn't caused by the fix, and it needs its own assessment.

## Recommendation

Close the bug once the fix is merged: verified through the real API with a local server, and with ordinary requests on the live site.
