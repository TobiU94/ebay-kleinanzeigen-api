# Research: URL Conversion Understands Website Search URLs

**Feature**: [spec.md](spec.md) | **Date**: 2026-12-11

Live findings from kleinanzeigen.de, recorded during specification (constitution VII). `/speckit-plan` adds the design decisions. Result counts change over time; what matters is that the compared URLs give the same count at the same moment.

## R1. Which URL forms does the website produce?

**Finding**: The website's search form (`/s-suchanfrage.html?keywords=…&categoryId=…&locationStr=…&radius=…&minPrice=…&maxPrice=…`) answers with a 301 redirect to a path-only URL. The forms for every combination tested are in the spec's Assumptions table. They follow one order:

```
/s-{category name}/{category filter values…}/{place}/preis:{min}:{max}/seite:{n}/{search term}/{code part}
```

- Every part is optional; the first part present gets the `s-` prefix (`/s-gaming-pc/k0`, `/s-weilburg/l14447r50`, `/s-preis::600`, `/s-seite:2/gaming-pc/k0`).
- The code part starts with `k0` exactly when a search term is set. It then holds `c{category id}`, `l{location id}`, `r{radius km}` (left out when no radius is chosen) and, joined with `+`, category filter codes (`autos.marke_s:volkswagen`).
- Page links on result pages put `seite:{n}` after the price, or after the first part when there is no price: `/s-pcs/weilburg/preis::600/seite:2/gaming-pc/k0c228l14447r50`, `/s-pcs/seite:2/c228`, `/s-weilburg/seite:2/l14447r50`.

## R2. Does the place part of the URL work as a location?

**Finding**: Yes, unchanged. "Gaming PC", category `228`, at most 600 €; each search built on the website, then repeated with the place part from its URL as `locationStr`:

| Place typed on the website | Place part, location code | Website | Place part as `locationStr` |
|---|---|---|---|
| Weilburg, 50 km | `weilburg`, `l14447r50` | 286 | 286 |
| Frankfurt am Main, 50 km | `frankfurt-am-main`, `l4292r50` | 355 | 355 |
| 35781 (postal code), 50 km | `35781`, `l4856r50` | 281 | 281 |
| Neustadt, 50 km | `neustadt`, `l41r50` | 167 | 167 |
| München, 20 km | `muenchen`, `l6411r20` | 185 | 185 |
| Neustadt an der Weinstraße, 20 km | `neustadt-an-der-weinstrasse`, `l5370r20` | 23 | 23 |
| Bad Homburg vor der Höhe, 20 km | `bad-homburg`, `l4349r20` | 106 | 106 |

The location ID is therefore not needed.

## R3. Does the search term part of the URL work as a search term?

**Finding**: Only with hyphens turned back into spaces.

| Search | Typed term | Path part unchanged | Hyphens → spaces |
|---|---|---|---|
| "Gaming PC", `c228`, ≤ 600 € | 5,650 | 5,112 (`gaming-pc`) | 5,650 (`gaming pc`) |
| "Grafikkarte RTX 3060", `c225` (website URL: 299) | 299 | 6 (`grafikkarte-rtx-3060`) | 299 |
| "T-Shirt Nike" (website URL `/s-t-shirt-nike/k0`: 9,189) | 10,256 | — | 9,189 (`t shirt nike`) |

The website itself loses a real hyphen when it writes the URL (last row), so turning hyphens into spaces reproduces what the URL finds.

## R4. Do converted values reproduce the website's count for the other forms?

**Finding**: Yes, for every form checked, comparing the website URL with the URL the structured search builds from the converted values:

| Website URL | Converted search | Count (both) |
|---|---|---|
| `/s-gaming-pc/k0` | `keywords=gaming pc` | 21,358 |
| `/s-weilburg/l14447r50` | `locationStr=weilburg&radius=50` | 2,784,274 |
| `/s-preis::600` | price ≤ 600 | 51,414,599 |
| `/s-weilburg/preis:100:600/seite:2/gaming-pc/k0l14447r50` | `keywords=gaming pc`, `locationStr=weilburg`, `radius=50`, 100–600 €, page 2 | 26–50 of 350 |
| `/s-pcs/weilburg/gaming-pc/k0c228l14447` (no radius) | with `c228`, `keywords=gaming pc`, `locationStr=weilburg` | 0 ("keine Ergebnisse") |

## R5. What does the current conversion return for these forms?

**Finding**: Every form in the spec's table is converted wrongly in at least one value (checked by running the current parser on 2026-12-11). Examples:

| Website URL | Current result | Problem |
|---|---|---|
| `/s-gaming-pc/k0` | `category_slug: s-gaming-pc`, `subcategory: k0` | search term filed as category |
| `/s-pcs/gaming-pc/k0c228` | `subcategory: gaming-pc` | search term lost |
| `/s-weilburg/gaming-pc/k0l14447r50` | `query: k0l14447r50`, `category_slug: s-weilburg` | code as search term, place as category |
| `/s-pcs/weilburg/c228l14447r50` | `subcategory: weilburg`, no `category_id` | place as subcategory; category, location, radius lost |
| `/s-pcs/weilburg/preis::600/seite:2/gaming-pc/k0c228l14447r50` | `query: gaming-pc` | hyphenated term (different results); category, location, radius lost |
| `/s-seite:2/gaming-pc/k0` | `query: k0`, `subcategory: gaming-pc` | code as search term |
| `/s-autos/volkswagen/weilburg/golf/k0c216l14447r50+autos.marke_s:volkswagen` | no `category_id`, no location | category, location, radius lost |

Why upstream didn't notice: its tests and README examples are car and caravan URLs without a place, mostly used with the URL-based search, which passes the URL on unchanged.
