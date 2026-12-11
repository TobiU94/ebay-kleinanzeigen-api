# Feature Specification: URL Conversion Understands Website Search URLs

**Feature Branch**: `feature/002-convert-url-website-urls`

**Created**: 2026-12-11

**Status**: On hold (2026-12-11). No current user of the URL-conversion request needs it; the search filters are being redesigned to mirror Kleinanzeigen's own search form first. If resumed, the conversion should become the reverse of that design. The research stays valid.

**Input**: User description: "Create a specification for the convert-url fix: the URL-conversion request misreads the URLs the Kleinanzeigen website produces. It returns the search term in a form that finds different listings, loses the location and radius, and files place names and search terms as categories. Feature 001 (category filter) depends on it."

## Clarifications

### Session 2026-12-11

- Q: How should the URL-conversion request report general website filters it can't convert, such as seller type, ad type, buy directly, parcel service and sort order? → A: Each as its own named unsupported value: `seller_type` (`anbieter:`), `ad_type` (`anzeige:`), `buy_now` (`direktkaufen:`), `parcel_service` (`paketdienst:`), `sort` (`sortierung:`), with the value as the website writes it (e.g. `privat`, `gesuche`, `neuste`). Any other `name:value` path part is kept under the existing unrecognised-filters group, so nothing is dropped.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Turn a website search into a structured search (Priority: P1)

An API user builds a search on the Kleinanzeigen website, for example "Gaming PC" within 50 km of Weilburg for 100 to 600 €, and wants to run the same search through the structured search request, maybe changing the search term in their own code later. They paste the website's URL into the URL-conversion request and get back the search term, place, radius, price range and page as parameters for the structured search. When they send those parameters, they get the same listings the website showed.

Today this fails for almost every URL the website produces: the search term comes back in hyphenated form ("gaming-pc") and finds different listings (6 instead of 299 for "Grafikkarte RTX 3060"), and the place and radius are lost or the place is reported as a category.

**Why this priority**: This is what the URL-conversion request is for. A conversion that changes the results without warning is worse than no conversion, because the user trusts it.

**Independent Test**: For each website URL form listed under Assumptions, convert the URL, send the converted parameters as a structured search, and compare the result count with the website's count for the original URL.

**Acceptance Scenarios**:

1. **Given** the website URL for "Gaming PC" within 50 km of Weilburg for 100 to 600 €, **When** the user converts it, **Then** the result is: search term "gaming pc", location "weilburg", radius 50, minimum price 100, maximum price 600, and nothing reported as unsupported.
2. **Given** that converted result, **When** the user sends it as a structured search, **Then** the total result count equals the website's count for the original URL.
3. **Given** the website URL for page 2 of the same search, **When** the user converts it, **Then** the page is 2 and all other values are as in scenario 1.
4. **Given** a website URL with only a search term, only a place, or only a price, **When** the user converts it, **Then** exactly that value comes back, and the converted search matches the website's count.

---

### User Story 2 - See exactly what cannot be converted (Priority: P1)

The user converts a URL that contains something the structured search cannot express, such as a category or a car brand. The conversion lists those parts as unsupported, under names that say what they are, and never passes them off as something else. A place is never reported as a category, a search term is never reported as a subcategory, and Kleinanzeigen's internal codes (`k0`, `l14447r50`) never show up as a search term.

**Why this priority**: The user decides from the unsupported list whether the structured search is good enough or whether they need the URL-based search instead. A wrong list leads to a wrong decision without any warning.

**Independent Test**: Convert URLs combining a category, category-specific filters, a place and a search term, and check every value in both groups against what the URL encodes.

**Acceptance Scenarios**:

1. **Given** the website URL for "Gaming PC" in category PCs near Weilburg, **When** the user converts it, **Then** search term, location and radius are supported, and the category ID and category name are listed as unsupported.
2. **Given** the website URL for "Golf" in category Autos, brand Volkswagen, near Weilburg, **When** the user converts it, **Then** search term, location and radius are supported, and the category, the brand and the brand's path part are listed as unsupported.
3. **Given** the website URL for "Gaming PC" in PCs near Weilburg, private sellers only, newest first, at most 600 € (`/s-pcs/weilburg/sortierung:neuste/anbieter:privat/preis::600/gaming-pc/k0c228l14447r50`), **When** the user converts it, **Then** search term, location, radius and price are supported, and seller type `privat` and sort order `neuste` are listed as unsupported next to the category data.
4. **Given** any website URL form, **When** the user converts it, **Then** no supported or unsupported value contains a Kleinanzeigen internal code or a part of the URL under the wrong name.

---

### User Story 3 - Existing conversions keep working (Priority: P2)

Users who already convert URLs written with query parameters (`?keywords=…&locationStr=…&radius=…`) or car and caravan URLs with brand, year and type filters get the same results as before, except where today's result is wrong under User Story 1 or 2.

**Why this priority**: The conversion is in use; correcting it must not break the cases that already work.

**Independent Test**: The existing automated tests for the URL-conversion request still pass; a test that asserts a wrong value is corrected, and the reason is noted.

**Acceptance Scenarios**:

1. **Given** a URL with search term, place and radius as query parameters, **When** the user converts it, **Then** the result is the same as today.
2. **Given** the caravan and car filter URLs from the README, **When** the user converts them, **Then** brands, year, article type and category data are reported as today.

---

### Edge Cases

- **Search term with a real hyphen**: The website itself turns "T-Shirt Nike" into `t-shirt-nike` in the URL. The conversion returns "t shirt nike", which finds the same listings as the website URL (9,189), not the originally typed term (10,256). The conversion matches the URL, which is all it can see.
- **Umlauts and multi-word places**: The website writes "München" as `muenchen` and "Bad Homburg vor der Höhe" as `bad-homburg`. These are returned unchanged as the location; Kleinanzeigen resolves them to the same place as the website.
- **Place without radius**: The website leaves the radius out (`k0c228l14447`). The conversion returns the location without a radius.
- **Search term as the only path part**: The website writes it as the first path part (`/s-gaming-pc/k0`, page 2: `/s-seite:2/gaming-pc/k0`). It is returned as the search term, not as a category.
- **No results**: A URL whose search has no results converts the same way; the converted search also returns no results.
- **Ambiguous place names**: "Neustadt" is resolved by Kleinanzeigen to one place, the same one for the website URL and for the converted search. Choosing between places of the same name is out of scope.
- **Unknown codes in the URL**: Category-specific filter codes the conversion doesn't recognise are still listed as unsupported, as today.
- **New general filters**: If the website adds a `name:value` path part the conversion doesn't know, it is listed under the unrecognised filters, never dropped and never read as place or search term.
- **Sort order only**: A URL that differs from another only in sort order finds the same listings in a different order. The sort order is still listed as unsupported, because the structured search always uses the website's default order.
- **State or region as place**: The website writes a state as the place (`/s-pcs/hessen/gaming-pc/k0c228l4279`, no radius). It is returned as the location like any other place.
- **Search term both in the path and as a query parameter**: The query parameter wins, as today.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The URL-conversion request MUST correctly read every website search URL form listed under Assumptions: any combination of search term, category, category-specific filters, place, radius, price and page.
- **FR-002**: A search term taken from the URL path MUST be returned with hyphens replaced by spaces.
- **FR-003**: A place taken from the URL path MUST be returned as the location, unchanged; a radius encoded in the URL MUST be returned as the radius in km.
- **FR-004**: Kleinanzeigen's internal location ID MUST NOT be reported as unsupported, because the returned location and radius express the same filter.
- **FR-005**: Price range and page MUST be read wherever the website puts them in the path, including a page part after the price.
- **FR-006**: Category ID, category name and category-specific filters (path parts and codes) MUST be reported as unsupported. They MUST NOT be reported as search term or location, and a place or search term MUST NOT be reported as category or subcategory.
- **FR-006a**: General website filters in the path MUST be reported as unsupported, each under its own name with the value as written in the URL: seller type (`anbieter:`) as `seller_type`, ad type (`anzeige:`) as `ad_type`, buy directly (`direktkaufen:`) as `buy_now`, parcel service (`paketdienst:`) as `parcel_service`, sort order (`sortierung:`) as `sort`. Any other `name:value` path part MUST be kept under the unrecognised filters.
- **FR-007**: No returned value MUST contain a Kleinanzeigen internal code (`k0`, `c…`, `l…r…`) as a search term, location or category name.
- **FR-008**: When nothing is reported as unsupported, sending the converted parameters as a structured search MUST return the same total result count as the original URL at the time of the request.
- **FR-009**: URLs with search term, place and radius as query parameters MUST convert as today.
- **FR-010**: The shape of the conversion response MUST stay the same: the same two groups and the same names for values that are already reported correctly today.
- **FR-011**: The API documentation MUST state which website URL forms are supported, and the changelog MUST list the values whose conversion changed.

### Key Entities

- **Website search URL**: The address of a Kleinanzeigen results page. It encodes in its path, in this order: category name, category-specific filter values, place, general filters (sort order, seller type, ad type, buy directly, parcel service), price range, page, search term, and a final code part that carries category ID, location ID, radius and category-specific filter codes.
- **Conversion result**: Two groups: parameters the structured search accepts (search term, location, radius, minimum and maximum price, page, page count), and everything else from the URL that the structured search cannot express.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For every website URL form under Assumptions without category data, the converted search's total result count equals the website's count for the original URL (100% of the forms).
- **SC-002**: For every URL form under Assumptions, 0 values are reported under the wrong name or contain an internal code.
- **SC-003**: All existing automated tests for the URL-conversion request pass. The only changed test is one that asserted a wrong value, and the change is noted in the changelog.
- **SC-004**: A user goes from a search built on the website to the same search through the structured search request in under 1 minute, using only the URL-conversion request.

## Assumptions

- **Website URL forms (verified live on 2026-12-11)**: the website's search form redirects to these URL forms (place Weilburg, location ID `14447`, category PCs `228`):

  | Filters set | Website URL path |
  |---|---|
  | search term | `/s-gaming-pc/k0` |
  | category | `/s-pcs/c228` |
  | place, radius | `/s-weilburg/l14447r50` |
  | price | `/s-preis::600` |
  | search term, place, radius | `/s-weilburg/gaming-pc/k0l14447r50` |
  | search term, category | `/s-pcs/gaming-pc/k0c228` |
  | category, place, radius | `/s-pcs/weilburg/c228l14447r50` |
  | search term, category, place (no radius) | `/s-pcs/weilburg/gaming-pc/k0c228l14447` |
  | search term, place, radius, price | `/s-weilburg/preis:100:600/gaming-pc/k0l14447r50` |
  | category, place, radius, price | `/s-pcs/weilburg/preis::600/c228l14447r50` |
  | search term, category, place, radius, price | `/s-pcs/weilburg/preis::600/gaming-pc/k0c228l14447r50` |
  | search term, category, brand, place, radius | `/s-autos/volkswagen/weilburg/golf/k0c216l14447r50+autos.marke_s:volkswagen` |

  Page 2 adds `seite:2` after the price, or after the first part if there is no price (`/s-seite:2/gaming-pc/k0`, `/s-pcs/seite:2/c228`). `k0` appears exactly when a search term is set. General filters go between place and price, e.g. `/s-pcs/weilburg/sortierung:neuste/anbieter:privat/preis::600/gaming-pc/k0c228l14447r50`; general filter codes such as condition are appended to the code part (`+global.zustand:like_new`) and are already listed as unrecognised today.
- **Converted values reproduce the website's results (verified live on 2026-12-11)**: details and counts are in [research.md](research.md).
- **The current conversion is wrong for every form above**: checked by running it on each URL on 2026-12-11. One existing test asserts the wrong value: `test_autos_category_only` expects `klima` in `/s-autos/klima/k0c216` to be a subcategory, but `k0` marks it as the search term.
- **Category stays unsupported here**: the structured search has no category parameter yet. Feature 001 adds it and then moves the category ID from unsupported to supported; this feature is its prerequisite.
- **Category-specific filters stay unsupported**: brand, year, type and similar filters exist only inside certain categories and remain available through the URL-based search.
- **Listing pages are out of scope**: only search result URLs are converted. Other Kleinanzeigen URLs behave as today.
