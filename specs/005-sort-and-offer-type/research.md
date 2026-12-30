# Research: Sort Order and Offer Type for the Search Endpoints

**Feature**: [spec.md](spec.md) | **Date**: 2026-12-30

Checks made on kleinanzeigen.de while reviewing the spec, before planning. They were plain HTTP requests, not requests through this API. Counts change over time; what matters is how they compare at the same moment. `/speckit-plan` adds its decisions to this file.

Unless noted, the search is `keywords=Gaming+PC&locationStr=Weilburg&radius=200`.

## R1. Does "offers only" work in the URL form the API builds?

Yes, with `adType=OFFER` as a query parameter.

| URL | Results |
|---|---|
| `/s-preis::600/s-seite:1/c228?…` | 2,661 (again 2,661 at the end) |
| same with `&adType=OFFER` | 2,626 |
| same with `&adType=WANTED` | 35 |
| website: `/s-pcs/weilburg/anzeige:angebote/preis::600/gaming-pc/k0c228l14447r200` | 2,626 |
| `/s-seite:1/c228?…` (no maximum price) | 5,658 |
| same with `&adType=OFFER&sortingField=SORTING_DATE` | 5,566 |

2,626 + 35 = 2,661, so every listing is either an offer or a wanted ad. The website link comes from the filter sidebar of the first result page. Page 2 with both options showed 26–50 of 2,626.

## R2. Does "newest" differ from the default order?

Only for some searches. The first page with `sortingField=SORTING_DATE` was compared with the one without it. Top listings (no date on the card) are left out, because they vary between requests.

| Search | Same listings in the same order? |
|---|---|
| Gaming PC, up to €600, no category | yes, 25 of 25 |
| "RTX 3060", Berlin, 20 km | yes, 25 of 25 |
| "sofa", no place | yes, 25 of 25 |
| "golf", category 216, Weilburg, 50 km | **no**, 22 of 25 in common, other order |

- Gaming PC in category 228 was compared together with `adType=OFFER`: also 25 of 25 on page 1 and on page 2, and on page 1 without a maximum price. The first pages had no wanted ads.
- `sortingField=RECOMMENDED` gave the same order as leaving it out (Gaming PC, category 228).
- In the "golf" search the default order had a listing from "Gestern, 21:35" before one from "Heute, 02:01".
- Sorting didn't change the total in any search.
- "golf" with `sortingField=SORTING_DATE` gave the same 25 listings in the same order as the website's own link (`/s-autos/weilburg/sortierung:neuste/golf/k0c216l14447r50`).
- The default isn't the same everywhere: the page reports `RECOMMENDED` ("Relevanz") for PCs and `MOBILEDE_RECOMMENDED` ("Empfohlen") for cars. This is another reason to send nothing for `recommended` (R5).
- In Chromium, the PC search with both options shows "Neueste" in the sort menu, and without them "Relevanz".

A test that "newest" works therefore needs a search like "golf" in cars, where the order differs.

## R3. How are the parameters named?

**Decision**: `sort` with `recommended` and `newest`; `offer_type` with `offers` and `wanted`.

**Rationale**: The names are short, English like the existing parameters, and say what they do. The API's values don't depend on Kleinanzeigen's, so a change there only affects the URL builder.

`offer_type` is the website's "Angebotstyp", and its values are the two entries of that menu, "Angebote" and "Gesuche". The menu has no entry for both.

**Alternatives considered**:

- A value `all`: not an entry on the website, and the same as leaving the option out.
- Kleinanzeigen's own names and values (`sortingField=SORTING_DATE`, `adType=OFFER`): technical, and clients would break if Kleinanzeigen renamed them.
- A switch such as `offers_only=true`: the spec asks for an offer type with a value, and a switch couldn't be extended to wanted ads.

## R4. How are wrong values rejected?

**Decision**: Declare the allowed values as `Literal` types and let FastAPI validate them.

**Rationale**: Tested on 2026-12-30 with the locked FastAPI 0.141.1 in the devcontainer image. `cheapest`, `Newest` and an empty value for `sort`, and `wanted` (not supported at that time) and an empty value for `offer_type`, all gave 422. The message names the allowed values: `Input should be 'recommended' or 'newest'`. This happens before the endpoint runs, so nothing is requested from Kleinanzeigen. The allowed values also appear in the API docs.

**Alternatives considered**: checks in the endpoints (more code for the same result); passing values on unchecked (Kleinanzeigen answers with HTTP 500).

## R5. What does "recommended" send to Kleinanzeigen?

**Decision**: Nothing. The URL is the same as without the option.

**Rationale**: This meets FR-002 by design. `sortingField=RECOMMENDED` gave the same order live (R2), so sending it has no benefit.

**Alternatives considered**: sending `sortingField=RECOMMENDED`; it would make two URLs for the same search.

## R6. Are all top listings marked with `is_top_ad`?

**Finding**: No, not in cars. On 2026-12-30, the "golf" search with `sort=newest` (category 216, Weilburg, 50 km) had two top listings at the start. A dealer's listing had `topAd: false` in the page data, but `appliedFeatures: ["TOP_AD"]` and no date on its card. The API reads only `topAd`, so it returned `is_top_ad: false`. In the PC search, both fields agreed.

**Decision**: Not fixed in this feature. The bug existed before, and fixing it changes the response of existing searches (FR-006). It belongs on its own `feature/fix-<slug>` branch.

**Effect**: The order from Kleinanzeigen is right, but clients can't recognise such a listing as a top listing. With `min_publish_date`, an old one on the first page can also end the paging too early. The live test leaves out the first two places of car searches instead of relying on `is_top_ad`.

## R7. Why do some wanted ads have no title?

**Finding**: On 2026-12-30, 15 of 25 wanted ads on the website's first page had no embedded JSON-LD data. Those examined had no photo. The API reads the title from this data, so it returns `title: ""` although the card shows one in its `<h3>`. All 27 listings on the first page of offers had the data.

**Decision**: Not fixed in this feature, for the same reasons as R6. It affects any search that returns listings without a photo.

**Effect**: None on `sort` and `offer_type`. The live test skips wanted ads without a title, because it searches for the title.

## R8. Validation of the finished feature

Quickstart checks through the API on 2026-12-30, from 02:53 UTC. "Newest first" leaves out top listings; for "golf" the first two places are left out instead (R6). The URLs are those in [quickstart.md](quickstart.md).

| # | Result |
|---|---|
| 1 | "golf": not newest first by default, newest first with `sort=newest` (25 listings with a date) |
| 2 | PC search, two pages: newest first across both (50 listings with a date) |
| 3 | `offer_type=offers`: 2,628; website: 2,628; without the option: 2,663 |
| 4 | Automated check: the wanted ad "suche gaming pc budget 500-600" is found by its title without the option and is gone with it |
| 5 | Without `max_price`, both options: 5,567 results, newest first, 2 of the 27 listings on page 1 without a price |
| 6 | Category `99999` with both options: 27 listings and the warning |
| 7 | `sort=cheapest`, `sort=` and `offer_type=wanted`: 422 with the allowed values, on both endpoints |
| 8 | `GET /inserate-detailed`: PC search with both options 2,628 results, newest first; "golf" newest first |

`offer_type=wanted` was added afterwards, so row 7 shows the state before it. Checked on 2026-12-30, around 11:55 UTC:

- PC search with `offer_type=wanted`: 37 results, all from the "Gesuche" filter. The automated check compares the total with the website's wanted-ads URL and passed.
- API docs in Chromium: `sort` and `offer_type` are dropdowns on both endpoints, with `--` as the empty entry. Choosing `--` sends no parameter.
