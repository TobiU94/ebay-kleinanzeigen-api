# Bug Assessment: Search by URL returns missing or unrelated listings after page 1

- **Slug**: by-url-missing-pages
- **Created**: 2026-12-28
- **Source**: pasted text
- **Verdict**: valid
- **Severity**: high

## Report (verbatim or summarized)

> POST /inserate-by-url returns only the listings of page 1 if the URL contains a search term: inject_page in scrapers/inserate_by_url.py puts seite:N after the term (/s-pcs/gaming-pc/seite:2/k0c228), and Kleinanzeigen returns no listings for that

Found while verifying [browser-pool-deadlock](../browser-pool-deadlock/test.md). The assessment shows that the bug is wider than reported. The URLs in this report were requested on www.kleinanzeigen.de with the owner's approval, one after another with pauses.

## Symptom

`POST /inserate-by-url` with `max_pages` above 1 goes wrong in three ways, always with `success: true`:

1. **Missing listings**: with a category and a search term, page 2 is empty, and the API stops there.
2. **Unrelated listings**: with a search term or a location but no category, page 2 comes from a search that ignores the term and the location.
3. **Empty result**: if the client passes the website's own page 2 URL of a search with only a term (`/s-seite:2/gaming-pc/k0`), the API requests `/gaming-pc/k0`, which showed a hit count but no listings in the check below. This affects `max_pages=1` too.

Expected: every page belongs to the search in the URL.

**Severity**: high, because the API silently returns wrong data, and the README's own example URL is affected. No data is damaged, and page 1 is right except in case 3.

## Reproduction

1. Start the API.
2. Send `POST /inserate-by-url` with one of the URLs below and `max_pages=2`.

Through the API on 2026-12-28 at commit `79e3737`:

| URL | Listings | `total_results` | Observation |
|---|---|---|---|
| `/s-pcs/gaming-pc/k0c228` | 27 | 11,011 | only page 1 |
| `/s-weilburg/gaming-pc/k0l14447r200` | 54 | 10,685 | the last ones include a VW Golf, a jacket and a job training offer |

Page 2 as the API requests it, compared with the website's own link to page 2 (on page 1 of each search):

| Search URL | API's page 2 | Hits there | Website's page 2 | Hits there |
|---|---|---|---|---|
| `/s-pcs/gaming-pc/k0c228` | `/s-pcs/gaming-pc/seite:2/k0c228` | no listings | `/s-pcs/seite:2/gaming-pc/k0c228` | 11,010 |
| `/s-pcs/preis:100:600/gaming-pc/k0c228` | `/s-pcs/preis:100:600/gaming-pc/seite:2/k0c228` | no listings | `/s-pcs/preis:100:600/seite:2/gaming-pc/k0c228` | 4,717 |
| `/s-pcs/weilburg/gaming-pc/k0c228l14447r200` | `/s-pcs/weilburg/gaming-pc/seite:2/k0c228l14447r200` | no listings | `/s-pcs/weilburg/seite:2/gaming-pc/k0c228l14447r200` | 5,818 |
| `/s-autos/volkswagen/klima/k0c216+autos.marke_s:volkswagen` (README) | `/s-autos/volkswagen/klima/seite:2/k0c216+…` | no listings | `/s-autos/volkswagen/seite:2/klima/k0c216+…` | 109,133 |
| `/s-weilburg/gaming-pc/k0l14447r200` | `/s-weilburg/gaming-pc/k0l14447r200/s-seite:2` | 56,194,243 | `/s-weilburg/seite:2/gaming-pc/k0l14447r200` | 10,687 |
| `/s-weilburg/preis::600/gaming-pc/k0l14447r200` | `/s-weilburg/preis::600/gaming-pc/k0l14447r200/s-seite:2` | 50,065,086 | `/s-weilburg/preis::600/seite:2/gaming-pc/k0l14447r200` | 7,171 |
| `/s-weilburg/l14447r200` | `/s-weilburg/l14447r200/s-seite:2` | 56,194,243 | `/s-weilburg/seite:2/l14447r200` | 28,214,393 |
| `/s-gaming-pc/k0` | `/s-gaming-pc/k0/s-seite:2` | 56,194,243 | `/s-seite:2/gaming-pc/k0` | 20,715 |
| `/s-preis:100:600/gaming-pc/k0` | `/s-preis:100:600/gaming-pc/k0/s-seite:2` | 6,175,865 | `/s-preis:100:600/seite:2/gaming-pc/k0` | 6,251 |
| `/s-anzeige:angebote/gaming-pc/k0` | `/s-anzeige:angebote/gaming-pc/k0/s-seite:2` | 55,769,632 | `/s-anzeige:angebote/seite:2/gaming-pc/k0` | 20,472 |

Every website link returned listings 26 to 50 with the same hit count as page 1, give or take a few.

**Not affected**: `/s-autos/anzeige:angebote/preis::15000/c216` (category without a term) and `/s-seite:1?keywords=Gaming+PC` (term in the query string). `GET /inserate` and `GET /inserate-detailed` build their URLs elsewhere.

## Suspected Code Paths

- `scrapers/inserate_by_url.py` `inject_page()`: all three cases
  - puts `seite:N` directly before the filter segment, so after the term
  - `^k?\d*c\d+` recognizes the filter segment only if it contains a category; `k0`, `k0l14447r200` and `l14447r200` fall through to appending `s-seite:N` at the end
  - drops a leading `s-seite:N` together with the `s-` that every search path starts with
- `scrapers/inserate_by_url.py` `scrape_by_url()`: stops at an empty page without reporting it

## Root Cause Hypothesis

`inject_page` doesn't follow the website's rule for the page segment. In every URL checked, the website puts it before the search term, or directly before the filter segment if there is no term, and the first segment of the path carries the prefix `s-`. A filter segment starts with `k` exactly when the path contains a term. Confidence: high.

The function has no offline tests. `tests/test_inserate_by_url_live.py` requests 2 to 4 pages of an affected URL and should therefore fail today, but it is a live test, so CI doesn't run it. It wasn't run for this assessment.

## Proposed Remediation

**Preferred**: rewrite the placement in `inject_page`:

1. Take the `s-` prefix off the path and remove any existing page segment (`seite:N` or `s-seite:N`).
2. If the last segment is a filter segment (any combination of `k…`, `c…`, `l…`, `r…` and attributes after `+`), insert `seite:N` before it, or before the term in front of it if the segment starts with `k`. Otherwise append `seite:N`, as today.
3. Put `s-` back in front of the first segment.

**Alternatives**:
- Follow the page 2 link found on page 1. It always matches the website, but depends on the page's markup and needs a larger change to the scraper.

**Files likely to change**:
- `scrapers/inserate_by_url.py`
- `tests/test_inject_page.py` (new)
- `README.md` (changelog)

**Tests to add or update**:
- Page 2 for every URL in the table and for both unaffected URLs, with the website's URL as the expected value
- Pasted page 2 URLs: page 1 is the original search, page 3 replaces the number
- Afterwards: `tests/test_inserate_by_url_live.py`, and a live check that `total_results` stays the same on page 2

## Risks & Considerations

- Requests and responses keep their format, but clients get different, correct listings.
- Searches that stopped at the empty page 2 now load all requested pages, 2 seconds apart, so they take longer and send more requests.
- A wrong page is still not reported to the client. A warning would change the response and is a separate decision.

## Open Questions

None that block the fix. Paths without a filter segment and without a query string (such as `/s-autos`) were not checked; the fix leaves their handling as it is.
