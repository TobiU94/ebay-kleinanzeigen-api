# Research: Category Filter for Search Requests

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-10

All findings below come from live requests to kleinanzeigen.de on 2026-12-10. Result counts change over time; what matters is how they change relative to each other.

## R1. Which URL shape applies a category when the API only knows the category ID?

**Decision**: Take the URL `GET /inserate` builds today and append one path segment, `/c{category_id}`, after the page segment:

```
today:          https://www.kleinanzeigen.de/s-preis::600/s-seite:1?keywords=Gaming+PC&locationStr=Weilburg&radius=200
with category:  https://www.kleinanzeigen.de/s-preis::600/s-seite:1/c228?keywords=Gaming+PC&locationStr=Weilburg&radius=200
```

Everything else stays as it is: price and page segments, and search term, location and radius as query parameters.

**Rationale**: This is the smallest possible change, it needs only the numeric ID, and live it gave exactly the same result counts as the website's own search form:

| URL (search term "Gaming PC", Weilburg, 200 km as query parameters, unless noted) | Results |
|---|---|
| website search form (`/s-suchanfrage.html?…&categoryId=228&maxPrice=600`) | 2,936 |
| `/s-preis::600/s-seite:1/c228?…` | 2,936 |
| `/s-preis::600/s-seite:2/c228?…` | 26–50 of 2,936 |
| `/s-preis:100:600/seite:1/c228?…` | 2,687 |
| `/s-seite:2/c228?…` (no price) | 26–50 of 6,120 |
| `/s-seite:1/c228?locationStr=Weilburg&radius=200` (no search term) | 24,682 |
| `/s-seite:1/c228` (category only) | 48,659 |
| `/s-seite:1/c161?…` (parent category "Elektronik") | 10,868 |
| `/s-preis::600/s-seite:1?…` (today's URL, no category) | 7,440 |

All 27 listing links on the `c228` result page end in `-228-<location>`, so the category was applied.

**Alternatives considered**:
- *The website's own format with the category's URL name and the search term in the path* (`/s-pcs/preis::600/gaming-pc/k0c228`). This needs the category's URL name (`s-pcs`), which the API doesn't have (spec: ID only), and the search term turned into URL form (umlauts, special characters). It's not needed.
- *Going through the website's search form* (`/s-suchanfrage.html`). It also resolves the location to an ID, but it costs an extra redirect on every page request and makes paging depend on parsing the redirected URL. Rejected as more moving parts for the same results.

## R2. Does the location keep working once a category is set?

**Decision**: Keep sending the location as a plain place name (`locationStr`) with `radius`. No translation into Kleinanzeigen's location ID.

**Rationale**: With `c228` and "gaming pc", Kleinanzeigen reported 6,115 results within 200 km of Weilburg, 573 within 50 km and 13 within 10 km. Page titles say "in Weilburg".

**Alternatives considered**: Turning the place name into Kleinanzeigen's location ID (`l14447`) first. Not needed; it would add a request and a way to fail.

## R3. Does the price filter keep working with a category?

**Decision**: Yes, in today's format. No change to the price segment.

**Rationale**: `/s-preis::600/s-seite:1/c228` gives 2,936 (correct), `/s-seite:1/c228` without price gives about 6,120. The price is only ignored when `s-preis:` comes *after* the category's URL name (`/s-pcs/s-preis::600/…` gave 6,115), which this design never produces. Because a dropped filter is silent, the acceptance test for User Story 2 has to check that adding the price limit lowers the result count, not just that results come back.

## R4. What does Kleinanzeigen do with an unknown category ID?

**Decision**: Nothing special in the API. Let the browser follow Kleinanzeigen's redirect and return what Kleinanzeigen shows (FR-009).

**Rationale**: `/s-preis::600/seite:1/c99999?keywords=Gaming+PC&locationStr=Weilburg&radius=200` is redirected to `/s-weilburg/preis::600/gaming-pc/k0l14447r200` and returns 7,441 results, the same search without the category. The page fetch already follows redirects, so the API automatically behaves like the website.

**Several pages (live, 2026-12-27)**: The redirect keeps the page number. `/s-preis::600/s-seite:{n}/c99999?keywords=Gaming+PC&locationStr=Weilburg&radius=200` went to `/s-weilburg/preis::600/seite:2/gaming-pc/k0l14447r200` for page 2 and to `…/seite:3/…` for page 3. Pages 1 to 3 showed 1–25, 26–50 and 51–75 of 7,213; pages 1 and 2, and pages 2 and 3, had no listings in common. In the same session, `c228` with the price limit gave 2,762, the same as the search form, and 5,830 without the limit.

## R5. Where is the change made?

**Decision**: Move the URL building into one pure function shared by both search endpoints.

**Rationale**: `main.py` registers `routers/inserate_ultra.py` as `GET /inserate` and `routers/inserate_detailed_ultra.py` as `GET /inserate-detailed` (via `_ROUTER_MODULES`). Both call `ultra_optimized_scrape_inserate` in `scrapers/inserate_ultra_optimized.py`, which builds the URL inline (lines 590–615 after the upstream sync). A pure function (inputs → URL string, no browser) can be unit-tested without network access, so CI can run it (CI runs `pytest -q`, which skips tests marked `integration`).

**Update after the upstream sync**: the unused copies of the routers and scraper (`routers/inserate.py`, `routers/inserate_detailed.py`, `scrapers/inserate.py`) were deleted upstream, so only one URL builder is left to change.

## R6. How do tests prove a listing belongs to the category?

**Decision**: For a leaf category (one without subcategories, such as `228` PCs), check that every listing's `url` ends in `-{category_id}-{location_id}`.

**Rationale**: Kleinanzeigen's listing links have the form `/s-anzeige/{slug}/{adid}-{category_id}-{location_id}` (already documented in the README). For a parent category such as `161`, links carry the subcategory's ID, so the check only works for leaf categories. The live tests use `228`.

For a parent category, compare result counts instead: it must return more than one of its subcategories and less than a search without a category. Live on 2026-12-27, `/s-seite:1/c161?keywords=Gaming+PC&locationStr=Weilburg&radius=200` gave 10,518; the same search gave 5,826 in `c228` and 10,684 without a category. The first `c161` page held 22 listings from `228`, 4 from `225` and 1 from `173`, none with `161`.

## R7. How are malformed category values rejected (FR-008)?

**Decision**: Declare the parameter as an optional integer with a minimum of 1 using the web framework's built-in validation. Non-numbers, `0` and negative numbers get the framework's standard 422 response, which names the parameter and the problem.

**Rationale**: It matches how the existing parameters (`page_count` with `ge=1`) are validated. There's no upper bound because Kleinanzeigen's IDs aren't documented; an unknown but well-formed ID is handled by R4.

## R8. How do users get from a website URL to the category ID?

**Decision**: They read it off the URL: the number after `c` in the last path part, e.g. `228` in `/s-pcs/weilburg/preis::600/gaming-pc/k0c228l14447r200`. The README explains this. `POST /convert-url` stays unchanged.

**Rationale**: It needs no code, and every website URL with a category selected contains the ID.

**Alternatives considered**: Reporting the ID through `POST /convert-url`. Live checks on 2026-12-11 showed that it misreads the URLs the website produces when a place is set, including the category ID. Fixing that is feature 002 (`002-convert-url-website-urls`), which is on hold, so this part is deferred.

## R9. Does the finished feature match the website?

**Finding (live, 2026-12-27)**: Yes. Results of the [quickstart](quickstart.md) checks against the running API ("Gaming PC", unless noted):

| Check | Filters | `total_results` | Listings returned | Categories in listing URLs | `time_taken` |
|---|---|---|---|---|---|
| 1 | none | 20,743 | 27 | `228`, `225` | 3.8 s |
| 2 | `c228` | 11,089 | 27 | only `228` | 4.6 s |
| 3 | `c228`, Weilburg, 200 km, max. 600 €, 2 pages | 2,757 | 53, highest price 600 € | only `228` | 7.7 s |
| 4 | as 3, but 10 km and 1 page | 4 | 14 (see below) | only `228` | 2.4 s |
| 5 | `c228` without search term | 48,214 | 27 | only `228` | 3.4 s |
| 6 | `c99999` | 20,743, same as check 1 | 27 | `228`, `225` | 3.9 s |

- **Website comparison (SC-002)**: the search form with the filters of check 3 led to `/s-pcs/weilburg/preis::600/gaming-pc/k0c228l14447r200` and also reported 2,757.
- **Check 7**: `abc`, `0` and `-5` gave a 422 naming `category_id` on both endpoints.
- **Checks 8 and 10**: covered by `tests/test_category_live.py`, which passed.
- **Check 9**: one page request with and without the category. The times are an indication only.

**Known limitation, not caused by this feature**: when a search has few hits, Kleinanzeigen adds a block of alternative listings from further away (`srchrslt-adtable-altads`), and the scraper returns those too. In check 4, 10 of the 14 listings came from that block, up to 18 km away. The same happens without a category: "Gaming PC" within 5 km of Weilburg, at most 600 €, reported 1 hit and returned 11 listings. `total_results` is correct in both cases. Filtering them out would change existing searches (FR-003), so it needs its own spec.
