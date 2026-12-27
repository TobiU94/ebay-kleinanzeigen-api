# Feature Specification: List Categories

**Feature Branch**: `feature/003-list-categories`

**Created**: 2026-12-27

**Status**: Draft. To be continued with `/speckit-plan` once feature 001 is merged.

**Input**: User description: "Add a new endpoint GET /categories that returns all Kleinanzeigen categories (ID, name, parent category, path such as "Elektronik > PCs"), so that client applications, in particular a bot that translates user instructions into searches, can choose a valid category ID for the basic and the detailed search. The client picks the category itself; the API does not guess, and embeddings or semantic matching are out of scope."

## Clarifications

### Session 2026-12-27

- Q: Should a search tell the client that its category ID doesn't exist? → A: Yes, with a warning in the response. The results stay the same as on the website, and there is no error. This adds to feature 001 (FR-009), where such a search gives no hint.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Get all categories in one request (Priority: P1)

A bot turns a user's instruction, such as "find me a gaming PC near Weilburg for up to 600 €", into a search. The search filters by category ID ([feature 001](../001-search-category-filter/spec.md)), but nothing in the API tells the bot which IDs exist or what they stand for. With this feature the bot requests the list of all categories, picks "Elektronik > PCs" and searches with the ID `228`.

**Why this priority**: This is the whole feature. Without it, every client has to keep its own copy of the list, or make up IDs.

**Independent Test**: Request the list and compare it with Kleinanzeigen's category overview: same categories, IDs, names and parents.

**Acceptance Scenarios**:

1. **Given** the API is running, **When** a client requests the categories, **Then** it receives every category on Kleinanzeigen's category overview, each with its ID, name, parent and path.
2. **Given** the list, **When** the client searches with the ID of a category that has no subcategories, **Then** every returned listing is in that category.
3. **Given** the list, **When** the client looks up PCs, **Then** it finds the ID `228`, the parent `161` and the path "Elektronik > PCs".

---

### User Story 2 - Tell categories with the same name apart (Priority: P1)

The bot looks for "Altenpflege" and finds two categories: one under "Dienstleistungen" (`288`), one under "Familie, Kind & Baby" (`236`). The path shows the difference, so it can choose the one the user means or ask.

**Why this priority**: 11 names occur twice. With names alone, a client would search in the wrong place without noticing.

**Independent Test**: Check that no two entries in the list have the same path, and that all entries with the same name have different paths.

**Acceptance Scenarios**:

1. **Given** the list, **When** a client looks for the name "Elektronik", **Then** it finds `161` with the path "Elektronik" and `293` with the path "Dienstleistungen > Elektronik".
2. **Given** a top-level category, **When** a client reads its entry, **Then** the entry has no parent, and its path is its name.

---

### User Story 3 - Rely on the list (Priority: P2)

The bot runs unattended. It expects the list to be current, and to be available even when Kleinanzeigen's overview can't be read for a while. It must never mistake an incomplete list for the full one.

**Why this priority**: The list is useful without this, but an outdated or partial list leads to wrong searches that nobody notices.

**Independent Test**: Make the overview unavailable after the list was read once and check that the list is still returned with its original date. Repeat without an earlier list and check that the request fails with a clear error.

**Acceptance Scenarios**:

1. **Given** a list read less than 24 hours ago, **When** a client requests the categories, **Then** it gets that list without a new request to Kleinanzeigen.
2. **Given** an older list and an overview that can't be read, **When** a client requests the categories, **Then** it gets the older list, including the time it was read.
3. **Given** no earlier list and an overview that can't be read, **When** a client requests the categories, **Then** it gets an error that names the reason, not an empty or partial list.

---

### User Story 4 - Notice an unknown category ID (Priority: P2)

The bot searches with an ID that doesn't exist, because it made it up or uses an old list. Kleinanzeigen ignores the ID and shows listings from all categories. The response now contains a warning, so the bot can correct the ID instead of presenting unfiltered results as a match.

**Why this priority**: Clients that only use IDs from the list don't need it. For all others, it's the only sign that the filter didn't apply.

**Independent Test**: Run the same search with an unknown ID and without a category: same listings, but only the first has a warning.

**Acceptance Scenarios**:

1. **Given** the unknown ID `99999`, **When** a client uses it in the basic or the detailed search, **Then** the response has the listings of the search without a category and a warning that names `99999`.
2. **Given** an ID from the list, or no category, **When** a client searches, **Then** the response has no such warning.
3. **Given** the category list can't be read, **When** a client searches with any category ID, **Then** the search works as usual, without a warning about the category.

---

### Edge Cases

- **Parent and subcategory with the same name**: "Nachbarschaftshilfe" (`400`) contains "Nachbarschaftshilfe" (`401`). Both are listed; the path of the second is "Nachbarschaftshilfe > Nachbarschaftshilfe".
- **Special characters**: Names such as "Künstler/-in & Musiker/-in" are returned as shown on the website, with umlauts and `&`.
- **Kleinanzeigen changes its categories**: Added, renamed or removed categories appear in the list after at most 24 hours.
- **Kleinanzeigen changes the overview page**: If no categories can be read from it, this counts as "can't be read" (User Story 3), not as an empty list.
- **Several clients at once**: Simultaneous requests without a current list lead to one request to Kleinanzeigen, not one per client.
- **Kleinanzeigen adds a category within the 24 hours**: A search with its ID returns the right listings, but may carry the warning until the list is read again. The warning therefore says that the ID isn't in the current list.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The API MUST offer a request that returns all categories shown on Kleinanzeigen's category overview, in one response and without required parameters.
- **FR-002**: Each category MUST have its numeric ID, its name as shown on the website, its parent's ID (none for a top-level category) and its path from the top level, with the names separated by " > ".
- **FR-003**: The IDs MUST be the ones the search endpoints accept as a category filter.
- **FR-004**: Every ID and every path MUST occur only once in the list.
- **FR-005**: The categories MUST be returned in the order of the website, with each subcategory after its parent.
- **FR-006**: The response MUST say when the list was read from Kleinanzeigen.
- **FR-007**: The list MUST be at most 24 hours old, as long as Kleinanzeigen's overview can be read. Requests within that time MUST NOT cause further requests to Kleinanzeigen.
- **FR-008**: If the overview can't be read, the API MUST return the last list it has read; if there is none, it MUST answer with an error that names the reason. It MUST NOT return an empty or partial list as if it were complete.
- **FR-009**: The API MUST NOT suggest or choose a category. Choosing one is up to the client.
- **FR-010**: A search with a category ID that isn't in the list MUST return the same listings as without this feature, plus a warning that names the ID and says that the category filter probably didn't apply. This holds for the basic and the detailed search.
- **FR-011**: If the category list isn't available, a search MUST still work, without a warning about the category.
- **FR-012**: The API documentation MUST describe the request and show how to get from the list to a category search. It MUST recommend that clients only use IDs from the list, and describe the warning.

### Key Entities

- **Category**: A Kleinanzeigen listing category with ID, name, parent and path. Categories form a tree with two levels: a top-level category includes the listings of its subcategories.
- **Category list**: All categories together with the time they were read from Kleinanzeigen.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The list contains 100% of the categories on Kleinanzeigen's overview at the time it was read, and no others.
- **SC-002**: For a sample of at least 10 categories without subcategories, from different top-level categories, a search with the listed ID returns only listings from that category.
- **SC-003**: A client can get from a category name to a working category search with two requests to the API and no other source.
- **SC-004**: No matter how many clients ask, the API reads the overview from Kleinanzeigen at most once in 24 hours while that succeeds.
- **SC-005**: Existing searches return the same listings as before.
- **SC-006**: 100% of searches with an ID that isn't in the list carry the warning, and no search with a listed ID or without a category does.

## Assumptions

- **Depends on feature 001**: The category filter must be merged first; without it, the IDs can't be used in a search.
- **Source (verified live on 2026-12-27)**: `https://www.kleinanzeigen.de/s-kategorien.html` lists 164 categories on two levels, 15 of them top-level. All 164 IDs and all 164 paths are unique; 11 names occur twice. It has no descriptions, so the path is the only context a client gets.
- **Read live and kept for a while, not stored in the project**: A stored list would become outdated without anyone noticing. Categories change rarely, so 24 hours is current enough.
- **The full list is small enough for a client to read at once**: 164 entries need no paging, search or filtering.
- **Out of scope**: suggesting a category for a search term, embeddings or other semantic matching, category names as a search filter, translations, and the filters that exist only inside a category (such as car brand).
- **Listing counts are left out**: The overview also shows the number of listings per category. No client needs it so far, and it would change with every reading.
