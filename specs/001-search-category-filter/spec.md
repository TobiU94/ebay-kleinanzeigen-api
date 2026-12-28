# Feature Specification: Category Filter for Search Requests

**Feature Branch**: `feature/001-search-category-filter`

**Created**: 2026-12-10

**Status**: Released in v0.2.0 (PR #5 spec, PR #10; 2026-12-28)

**Input**: User description: "we want to extend the api request that it automatically also includes a filter by category."

## Clarifications

### Session 2026-12-10

- Q: When the request should "automatically also include a filter by category", does the caller add the category, or does the API work it out? → A: The category is an optional filter the caller adds to the search request; without it, the search works as it does today. The API never guesses or defaults a category.
- Q: Should the category be given as Kleinanzeigen's numeric ID, by name, or both? → A: Numeric ID only (e.g. `228`). Users read the ID from the website URL; looking up or listing categories by name is out of scope.
- Q: If a category ID is well-formed but Kleinanzeigen doesn't recognise it, what should the API return? → A: Whatever the website returns. Kleinanzeigen drops an unknown category and shows the search without it, so the API does the same: no error, and the listings of the uncategorized search. (Revised the same day: the first answer was "an error with no listings"; it changed once the live test showed what the website does.)
- Q: Should the category filter go on every search endpoint, or only on the basic search? → A: Every live search endpoint, with identical behaviour. That is the basic search and the detailed search (which also fetches each listing's full details). Code for search endpoints that the running API does not load is out of scope.

### Session 2026-12-11

- Q: For a website URL that combines a category with a location, what must the URL-conversion request deliver? → A: Superseded on 2026-12-27: the URL-conversion request is no longer part of this feature.

### Session 2026-12-27

- Q: Should the first version of the category filter ship without the URL-conversion request reporting the category ID? → A: Yes. User Story 3 and FR-010 are deferred to a later feature, because they need feature 002 (`002-convert-url-website-urls`), which is on hold. The API documentation explains how to read the ID from a website URL instead.
- Q: How is it verified that the category filter doesn't slow searches down? → A: By the number of page requests, not by time. Live response times for the same page varied by up to 80% (2026-12-27), so a 10% limit can't be measured reliably.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Search within one category (Priority: P1)

An API user wants listings from one Kleinanzeigen category only, for example "Gaming PC" in the "PCs" category. Today the structured search request accepts a search term, location, radius and price range, but not a category, so results include unrelated listings (accessories, gaming chairs, consoles). With this feature the user adds a category to the same search request, and every returned listing comes from that category, just as when they pick a category on the Kleinanzeigen website.

**Why this priority**: This is the whole feature. Without it, users who need a category have to build a URL on the website by hand and use the URL-based endpoint instead.

**Independent Test**: Send a search with a search term and a category and check that every returned listing belongs to that category. Send the same search without a category and check that the results are unchanged from today.

**Acceptance Scenarios**:

1. **Given** the PCs category, **When** a user searches for "Gaming PC" with that category, **Then** every returned listing is in the PCs category.
2. **Given** a category, **When** a user searches with the category only and no search term, **Then** the API returns the newest listings in that category.
3. **Given** any existing search, **When** a user sends it without a category, **Then** the results match what the API returns today.

---

### User Story 2 - Combine category with location, radius and price (Priority: P1)

The user wants to combine all the filters they would set on the website: for example "Gaming PC", PCs category, within 200 km of Weilburg, at most 600 €. All filters must apply at the same time.

**Why this priority**: A category filter that silently drops the location or price filter would give wrong results without any warning. That makes it part of the minimum viable feature, not an extra.

**Independent Test**: Send one search with search term, category, location, radius and maximum price. Check that every result is in the category, within the radius and at or under the price.

**Acceptance Scenarios**:

1. **Given** a search for "Gaming PC" in PCs, within 200 km of Weilburg, at most 600 €, **When** the request is sent, **Then** every listing is in PCs, at or under 600 €, and located within 200 km of Weilburg.
2. **Given** the same filters set on the Kleinanzeigen website, **When** the user compares the website's result count with the API's total result count, **Then** both report the same number of results at the time of the request.
3. **Given** a search with a category and several result pages requested, **When** the request is sent, **Then** the category and all other filters apply on every page.

---

### User Story 3 - Deferred

Finding the category ID through the URL-conversion request is not part of this feature (see Clarifications, 2026-12-27). The number is kept so that references to User Story 4 stay valid.

---

### User Story 4 - Same filter on the detailed search (Priority: P3)

Besides the basic search, the API offers a detailed search that takes the same filters and also fetches each listing's full details. A user who switches between the two expects the category filter to work the same way on both.

**Why this priority**: The basic search is enough for most uses, so this comes last. It is still required (see Clarifications): an endpoint that silently ignored the category would return listings from every category.

**Independent Test**: Send the same category search to the basic and the detailed search and check that both return only listings from that category, and that both handle an unknown category the same way.

**Acceptance Scenarios**:

1. **Given** a category, **When** the user sends the same search to the basic and the detailed search, **Then** both return only listings from that category.
2. **Given** an unknown category ID, **When** the user sends it to the detailed search, **Then** it returns the same listings as the basic search, i.e. those of the search without the category (FR-009).

---

### Edge Cases

- **Unknown category**: The user passes a well-formed category ID that does not exist on Kleinanzeigen (e.g. `99999`). Like the website, the API drops the category and returns the results of the same search without it, with no error (FR-009).
- **Malformed category**: The user passes a value that cannot be a category (e.g. negative, or text where a number is expected). The request is rejected with a validation error naming the problem.
- **Top-level category**: The user passes a top-level category (e.g. "Elektronik"). Results include listings from all of its subcategories, as on the website.
- **No results**: The filters together match nothing. The API returns an empty result list, not an error.
- **Category without search term or location**: The API returns the category's newest listings nationwide.
- **Kleinanzeigen changes its category list**: A category that is renamed or removed behaves like an unknown category.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The structured search request MUST accept an optional category, supplied by the caller. The API MUST NOT infer a category from the search term or apply a default category.
- **FR-002**: When a category is given, every returned listing MUST belong to that category or one of its subcategories.
- **FR-003**: When no category is given, the search MUST behave exactly as it does today.
- **FR-004**: The category MUST combine with the search term, location, radius, minimum price and maximum price, with all filters applied together.
- **FR-005**: The category and all other filters MUST apply on every requested result page.
- **FR-006**: A search with a category MUST return the same listings as the same filters set on the Kleinanzeigen website, at the time of the request.
- **FR-007**: The category MUST be given as the numeric category ID the Kleinanzeigen website uses in its search URLs (e.g. `228`). Category names MUST NOT be accepted.
- **FR-008**: A malformed category value MUST be rejected with a validation error that names the invalid value.
- **FR-009**: For a well-formed category ID that Kleinanzeigen does not recognise, the API MUST behave like the website: no error, and the same listings Kleinanzeigen shows, which are those of the search without the category.
- **FR-010**: Deferred (see Clarifications, 2026-12-27). The URL-conversion request stays unchanged. The number is not reused.
- **FR-011**: The category filter MUST be available on both live search endpoints, the basic search and the detailed search, with identical behaviour, including the FR-008 validation error and the FR-009 handling of unknown categories.
- **FR-012**: The API documentation MUST describe the category filter, explain how to read a category's ID from a website URL (the number after `c` in the last path part, e.g. `228` in `k0c228l14447r200`), and give an example combining category, location, radius and price.

### Key Entities

- **Category**: A Kleinanzeigen listing category (e.g. "PCs", "Elektronik"), identified by Kleinanzeigen's own category identifier. Categories form a tree: a top-level category contains subcategories.
- **Search request**: The set of filters a user sends: search term, category, location, radius, price range and number of pages. All filters are optional and apply together.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For a set of test searches with a category, 100% of returned listings belong to the requested category.
- **SC-002**: For the example search ("Gaming PC", PCs, 200 km around Weilburg, at most 600 €), the API's total result count matches the website's count for the same filters at the same time.
- **SC-003**: All existing searches without a category return the same results as before the change, with all existing automated tests still passing.
- **SC-004**: A user can go from "I know the category name on the website" to a working category search in under 2 minutes, using only the API documentation and the Kleinanzeigen website.
- **SC-005**: A search with a category requests no more Kleinanzeigen result pages than the same search without one.

## Assumptions

- **Guessing or defaulting a category is out of scope** (see Clarifications): the API only applies a category the caller asks for.
- **Category given by numeric ID, not by name** (see Clarifications): names are ambiguous ("Sonstiges" exists under many parents) and a name list would need upkeep. Listing categories with their IDs is a possible follow-up feature, out of scope here.
- **One category per search**: The website allows one category at a time, so the API does too.
- **Category-specific filters are out of scope**: Filters that exist only inside certain categories (e.g. car brand, first registration year, fuel type) are not part of this feature. They remain available through the URL-based search.
- **Place names work together with a category (verified live on 2026-12-10)**: no translation of the location is needed. For "gaming pc" in category `228`, Kleinanzeigen reported 11,613 results nationwide; 6,115 within 200 km of Weilburg; 573 within 50 km; 13 within 10 km; and 2,935 within 200 km at most 600 €. Page 2 kept all filters.
- **Kleinanzeigen silently drops unknown category IDs (verified live on 2026-12-10)**: a search with category `99999` is redirected to the same search without a category, with no error. The redirect keeps the page number, so this also works for several pages (verified live on 2026-12-27). Per FR-009 the API passes this through unchanged.
- **The price filter can be silently ignored, depending on how the URL is built (verified live on 2026-12-10)**: Kleinanzeigen ignored the price limit in one tested URL form with a category (6,115 results, the same as with no limit), while other forms applied it correctly (2,936). Details are in [research.md](research.md) (R3). Because a dropped filter is silent, the acceptance test for User Story 2 must check that the price limit actually lowers the result count.
- **No dependency on feature 002**: the only part that needed it, User Story 3, is deferred.
- **Ambiguous place names are out of scope**: Kleinanzeigen already resolves names like "Neustadt" to one place without asking (here: Neustadt, Bremen). This happens today with or without a category and is not changed by this feature.
- **Category identifiers are stable**: Kleinanzeigen's category identifiers change rarely, so users can reuse an identifier across many searches.
