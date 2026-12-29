# Data Model: List Categories

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Nothing is written to disk. The category list lives in memory (research R3).

## Category

| Field | Type | Rules |
|---|---|---|
| `id` | integer | ≥ 1, unique in the list; the value `category_id` accepts |
| `name` | text | not empty; as shown on the website |
| `parent_id` | integer or null | ID of a top-level category; null for a top-level category |
| `path` | text | unique in the list; `name` for a top-level category, otherwise `<parent name> > <name>` |

## Category list

| Field | Type | Rules |
|---|---|---|
| `read_at` | datetime (UTC) | when the list was read from Kleinanzeigen |
| `categories` | list of Category | website order, each subcategory after its parent |

**Completeness check (FR-008)**: the whole list is rejected if

- it is empty,
- an entry has no ID or no name,
- an ID or a path occurs twice, or
- a top-level category has no subcategories.

## Category directory

Keeps the last list and the last failure, and decides when to read. Limits: a list is current for 24 hours; after a failed read, the next attempt is at least 5 minutes later.

| Last list | Last failed read | What a request that needs the list gets |
|---|---|---|
| current | any | the list, no read |
| none or too old | none, or 5 minutes ago or more | a new read; on success the new list |
| too old | less than 5 minutes ago, or the new read just failed | the old list with its original `read_at` |
| none | less than 5 minutes ago, or the new read just failed | "unavailable" with the reason of the last failure |

A successful read clears the last failure. A rejected list counts as a failed read. Simultaneous requests share one read (research R4).

A **refresh** (`GET /categories?refresh=true`, FR-013) ignores this table: it always reads. On success, the new list replaces the old one. On failure, it is "unavailable" with the reason even if there is an old list, which stays for all other requests. Reads never overlap, so simultaneous refreshes run one after another.

What "unavailable" means depends on the caller: `GET /categories` answers 503, a search returns its results without a category warning.
