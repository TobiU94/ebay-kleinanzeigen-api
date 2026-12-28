# Bug Fix: Search by URL returns missing or unrelated listings after page 1

- **Slug**: by-url-missing-pages
- **Fixed**: 2026-12-28
- **Assessment**: ./assessment.md
- **Status**: applied

## Summary

`inject_page` now puts the page number where the website puts it: before the search term, or directly before the filter segment if the path contains no term. A URL that already contains a page number keeps the `s-` at the start of its path.

## Changes

| File | Change | Notes |
|------|--------|-------|
| `scrapers/inserate_by_url.py` | modified | `inject_page` rewritten; it now also recognizes filter segments without a category |
| `tests/test_inject_page.py` | added | 48 offline tests |
| `README.md` | modified | Changelog entry under "Unreleased" |

## Tests Added or Updated

All in `tests/test_inject_page.py`. The first four run for 11 kinds of search URL, with the website's own links as the expected values:

- `test_page_two_matches_the_website`: the bug itself
- `test_page_one_of_a_page_two_url_is_the_original_search`: a URL copied from page 2
- `test_existing_page_number_is_replaced`
- `test_page_one_leaves_the_url_unchanged`
- `test_term_in_the_query_string_is_kept`: URLs like those of `GET /inserate`
- `test_path_without_search_prefix_is_not_changed_on_page_one`

## Local Verification

- `uv run pytest -q tests/test_inject_page.py`: 21 of the first 45 tests failed before the fix; with it, all 48 pass (three were added together with the fix)
- Whole offline suite: 213 passed. Lint on a fresh clone: passed

## Deviations from Assessment

- The `s-` is only put back if the path had it. Otherwise page 1 of other paths would change.
- Paths without a filter segment now get `seite:N` instead of `s-seite:N` at the end. Checked live on 2026-12-28: both forms return the same range and hit count, for `/s-preis::600/…?keywords=Gaming+PC` (26 - 50 of 14,110) and `/s-autos/…` (26 - 50 of 56,194,484).

## Follow-ups

- `/s-autos` without a category ID answers 404 on the website, but with a page number it returns listings from all categories. Such URLs aren't valid searches.
- The API doesn't tell the client when a page is unexpectedly empty. A warning would change the response and needs its own decision.
