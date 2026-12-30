# Feature Specification: Sort Order and Offer Type for the Search Endpoints

**Feature Branch**: `feature/005-sort-and-offer-type`

**Created**: 2026-12-30

**Status**: Released in v0.4.0 (PR #35; 2026-12-30)

**Input**: User description: "Sort order and offer type for the search endpoints. As a client that checks the same search regularly, I want to ask for the newest listings first and for offers only, so that the first result page contains new offers and no wanted ads ("Suche ..."). On GET /inserate and GET /inserate-detailed: an optional sort order with the values "recommended" and "newest", and an optional offer type with the value "offers", which leaves out wanted ads."

**Requested by**: DealHunter, `specs/006-category-search/spec.md` in the `dealhunter.ai` repository (story 4, FR-009, FR-012 and FR-013). It uses `GET /inserate` only.

## Clarifications

### Session 2026-12-30

- Q: Do top listings stay in the results when `min_publish_date` is used? → A: Only if they are new enough. The date filter removes older ones, as today.
- Q: Does paging stop right at the first page with an older listing? → A: Only on the first requested page. Later pages are loaded in groups, as today, so a few more can be requested.
- Q: How is it proven that wanted ads are removed? → A: A wanted ad from the website's own list is searched by its title, without and with the option.
- Q: Are both endpoints checked on the live site? → A: Yes, `GET /inserate-detailed` with one automated check.
- Q: What are the parameters called? → A: `sort` and `offer_type`.
- Q: Which offer types are there? (decided after trying the finished feature in the API docs) → A: "offers" and "wanted", like "Angebote" and "Gesuche" in the website's "Angebotstyp" menu. The website has no entry for both, so there is no value "all": leaving the option out returns both. The API docs show both options as dropdowns. This extends the original request, which had only "offers".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See the newest listings first (Priority: P1)

DealHunter runs the same searches regularly and reads only the first result page of each. Today that page is in Kleinanzeigen's default order "recommended". For some searches that is the same as newest first, for others it isn't, and Kleinanzeigen decides which. With this feature the client asks for the newest listings first and can rely on finding new listings at the top of the first page.

**Why this priority**: A client that reads only the first page never sees a new listing that is missing from it. On 2026-12-30 the default order already was newest first for DealHunter's "Gaming PC" search, but not for "golf" in cars (see [research.md](research.md), R2). For DealHunter the option is therefore mainly a guarantee, not a visible change. The existing `min_publish_date` doesn't solve it, because it only removes old listings from pages that were already loaded.

**Independent Test**: Run a search whose default order is not newest first, such as "golf" in category 216, with and without "newest". The order changes. With it, the listings other than top listings are in descending order of publication and in the same order as on the website sorted by newest.

**Acceptance Scenarios**:

1. **Given** a search with a term, category, place, radius and maximum price, **When** the client asks for "newest", **Then** the listings other than top listings are in descending order of publication.
2. **Given** the same search over two pages, **When** the client asks for "newest", **Then** the order continues from page 1 to page 2.
3. **Given** a search with paid top listings, **When** the client asks for "newest", **Then** the top listings are still in the results, possibly before newer listings, and are marked with `is_top_ad`.
4. **Given** any search, **When** the client asks for "recommended", **Then** it gets the same search as without a sort order.
5. **Given** a detailed search, **When** the client asks for "newest", **Then** the listings with their details are in the same order as in the basic search.
6. **Given** a client that requests page 1 and page 2 in separate requests, as DealHunter does, **When** it asks for "newest" in both, **Then** page 2 continues the order of page 1.

---

### User Story 2 - Leave out wanted ads (Priority: P1)

Some results are wanted ads ("Suche Gaming PC"), in which someone wants to buy. They are never useful to DealHunter and take up places on the only page it reads. With this feature the client asks for offers only.

**Why this priority**: Both options together make the first page useful, but each also has a benefit without the other.

**Independent Test**: Run a search that returns wanted ads, then run it again with "offers". The wanted ads are gone, and the total matches the website with the same filters.

**Acceptance Scenarios**:

1. **Given** a search that returns wanted ads, **When** the client asks for "offers", **Then** the results contain none, and the total is lower.
2. **Given** a search with several filters, **When** the client asks for "offers", **Then** the total is the one the website shows for the same filters.
3. **Given** a search over several pages, **When** the client asks for "offers", **Then** no page contains a wanted ad.
4. **Given** a search with an unknown category ID, **When** the client uses both options, **Then** the response still has the existing warning about the category, and both options still apply.
5. **Given** a search without a maximum price, which DealHunter sends in addition to find listings without a price, **When** the client asks for "offers" and "newest", **Then** both options apply and listings without a price are still in the results.
6. **Given** a search that has wanted ads, **When** the client asks for "wanted", **Then** it gets only wanted ads, and the total is the one the website shows for "Gesuche" with the same filters.
7. **Given** the API docs, **When** someone tries out a search, **Then** the sort order and the offer type are dropdowns with the allowed values and an empty entry, which leaves the option out.

---

### User Story 3 - Learn about a wrong value right away (Priority: P2)

A client sends a value the API doesn't support, for example "cheapest". It gets an error that names the allowed values, instead of a failed search with no explanation.

**Why this priority**: Kleinanzeigen answers unknown values with an error of its own (HTTP 500), which looks like an outage to the client. The options also work without this story, as long as the client uses them correctly.

**Independent Test**: Send an unsupported value for each option. Each request is rejected with the allowed values, and nothing is requested from Kleinanzeigen.

**Acceptance Scenarios**:

1. **Given** an unsupported sort order, **When** the client searches, **Then** the request is rejected with status 422, the error names "recommended" and "newest", and nothing is requested from Kleinanzeigen.
2. **Given** an unsupported offer type, such as "all", **When** the client searches, **Then** the request is rejected in the same way and the error names "offers" and "wanted".

---

### Edge Cases

- **Neither option is used**: The requested Kleinanzeigen URLs and the response are exactly the same as before this feature.
- **Empty value or different capitalisation** (`Newest`): Rejected like any other unsupported value.
- **Imprecise dates**: Kleinanzeigen shows the minute for listings from today and yesterday, and only the day for older ones. Listings with the same published time have no order that can be checked. A listing without a date can't be checked either.
- **Top listings**: They can be older than the listings after them. The order therefore only applies to the other listings. The API doesn't move them, and only `min_publish_date` removes them.
- **A listing appears while several pages are being loaded**: Listings can move to the next page and turn up twice. As today, each listing is returned once per request. A client that loads the pages in separate requests has to remove repeats itself, as DealHunter does.
- **Results over several pages end early**: Both options also apply to the last page; there is no difference from a search without them.
- **"Newest" with `min_publish_date`** (`GET /inserate` only): Listings older than the date are removed, including top listings, as today. If the first requested page has an older listing that isn't a top listing, no more pages are requested. The pages after it are loaded in groups of up to 8, so the rest of a group is still requested when one of its pages has an older listing. With "newest", later pages then have no newer listings. In the default order they can, so the documentation recommends "newest" for this.
- **Details of a listing can't be fetched** (`GET /inserate-detailed`): The listing is left out, as today. The order of the others doesn't change.
- **No results**: An empty result with either option is a normal response, not an error.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `GET /inserate` and `GET /inserate-detailed` MUST accept an optional sort order with the values "recommended" and "newest".
- **FR-002**: "newest" MUST return the listings in the order the website shows for its newest-first sorting. "recommended" MUST give the same search as leaving the option out.
- **FR-003**: Both endpoints MUST accept an optional offer type with the values "offers" and "wanted". They MUST return the listings the website shows when it is limited to offers ("Angebote") or to wanted ads ("Gesuche"). Without the option, the results MUST contain both.
- **FR-004**: The two options MUST be independent of each other and MUST work with every existing filter of the endpoint: query, location, radius, `min_price`, `max_price`, `category_id`, `page`, `page_count` and, on `GET /inserate`, `min_publish_date`.
- **FR-005**: With several pages, both options MUST apply to every requested page.
- **FR-006**: Without the new options, the requested Kleinanzeigen URLs and the responses MUST stay exactly as they are today.
- **FR-007**: An unsupported value for either option MUST be rejected with status 422 before anything is requested from Kleinanzeigen. The error MUST name the allowed values.
- **FR-008**: Top listings MUST stay in the results where Kleinanzeigen puts them, whatever the sort order, and MUST stay marked with `is_top_ad`. The only exception is `min_publish_date`, which removes them if they are older, as today.
- **FR-009**: The response format MUST NOT change.
- **FR-010**: The warning about an unknown `category_id` MUST still appear when either or both options are used.
- **FR-011**: The API docs and the README MUST describe both options with their allowed values and the behaviour without them. They MUST say that top listings may come first whatever the sort order. The README MUST have a changelog entry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

SC-001 to SC-004 are checked on the live site. The date, the compared URLs and the observed results are recorded in the feature's `research.md`.

- **SC-001**: For "Gaming PC" with category 228, a place, a radius and a maximum price, newest first returns 100% of the listings other than top listings in descending order of publication, on page 1 and across pages 1 and 2. The same holds for page 1 of "golf" in category 216, where the order must also differ from the search without the option, compared at the same moment. If that search no longer shows a difference, another one that does is used. Listings from today and yesterday are compared by the minute, older ones by the day; equal times count as in order.
- **SC-002**: For the same search, offers only gives exactly the total the website shows with the same filters, compared at the same moment. This total is lower than the one without the option, as long as the search has wanted ads. Wanted ads only gives the total the website shows for "Gesuche" in the same way.
- **SC-003**: For a search term that returns at least one wanted ad without the option, the results with it contain none. Wanted ads are identified by the website's own wanted-ads filter, not by their title.
- **SC-004**: The same search with an unknown category and both options returns the existing warning.
- **SC-005**: 100% of requests with an unsupported value are rejected with the allowed values and cause no request to Kleinanzeigen.
- **SC-006**: 100% of the searches that worked before give the same requested URLs and the same response format without the new options.

## Assumptions

- **Known facts**: The research of 2026-12-11 (`docs/kleinanzeigen-search-filters.md`, sections R1, R3 and R5, on the branch `feature/kleinanzeigen-filter-research`, not merged into `develop`) found the website's values for both options. Newest first was compared with the website and gave the same order, apart from the top listings.
- **Offers only is confirmed**: Checked on the live site on 2026-12-30 ([research.md](research.md), R1). It gave the website's total, and offers and wanted ads added up to the unfiltered total.
- **"Newest" can look as if it had no effect**: Where the default order already is newest first, both searches give the same listings. A check that the option works needs a search where they differ.
- **Older versions ignore the options**: Versions before this feature accept unknown parameters without an error and return the unfiltered search. Clients have to pin a version that has them.
- **Sorting doesn't change the total**: A check of the sort order therefore has to compare the order of the listings, not the number of results. For the offer type, the total is the right check.
- **`min_publish_date` exists only on `GET /inserate`**: The description lists it among the filters of both endpoints. This feature doesn't add it to `GET /inserate-detailed`.
- **Parameter names**: `sort` and `offer_type`, the same on both endpoints.
- **Wanted ads aren't marked in the response**: The response has no field for the offer type, and because the format doesn't change, this feature doesn't add one.
- **Out of scope**: sorting by price, private or commercial sellers, shipping filters, category attributes, `POST /inserate-by-url`, and changes to `min_publish_date`. `POST /convert-url` also stays as it is.
