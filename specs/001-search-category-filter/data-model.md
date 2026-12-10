# Data Model: Category Filter for Search Requests

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Nothing is stored. The feature adds one request field and changes how the outgoing Kleinanzeigen URL is built.

## Search request

The filters accepted by `GET /inserate` and `GET /inserate-detailed`. All are optional and apply together.

| Field | Type | Rules | New? |
|---|---|---|---|
| `query` | text | free text, sent as `keywords` | existing |
| `location` | text | place name or postal code, sent as `locationStr` | existing |
| `radius` | integer | km, sent as `radius` | existing |
| `min_price` | integer | € | existing |
| `max_price` | integer | € | existing |
| `category_id` | integer | ≥ 1; Kleinanzeigen's numeric category ID (e.g. `228` PCs, `161` Elektronik) | **new** |
| `page` | integer | ≥ 1; first page to fetch | existing (from upstream) |
| `page_count` | integer | 1–20 on `/inserate`, 1–3 on `/inserate-detailed` | existing |
| `min_publish_date` | datetime | `/inserate` only | existing |

**Validation (FR-008)**: `category_id` that isn't an integer, or is < 1, is rejected with HTTP 422. A well-formed ID Kleinanzeigen doesn't know is **not** rejected; Kleinanzeigen's own fallback applies (FR-009).

## Search URL (derived, one per page)

Built from the search request and a page number by one shared function.

| Input | Without `category_id` (unchanged) | With `category_id` |
|---|---|---|
| price set | `/s-preis:{min}:{max}/s-seite:{page}` | `/s-preis:{min}:{max}/s-seite:{page}/c{id}` |
| no price | `/s-seite:{page}` | `/s-seite:{page}/c{id}` |
| query string | `?keywords=…&locationStr=…&radius=…` (only the parameters that are set, in this order) | same |

A missing `min` or `max` stays empty (`preis::600`, `preis:100:`), as today.

## Category

Not stored or modelled. A category is Kleinanzeigen's numeric ID. Categories form a tree; a parent ID (e.g. `161`) includes all its subcategories, a leaf ID (e.g. `228`) is the only ID found in its listings' URLs.

## URL-conversion result (`POST /convert-url`)

| Key | Before | After |
|---|---|---|
| `category_id` | under `unmapped` | under `inserate_params` |
| `category_slug`, `subcategory`, brand/year/type filters | under `unmapped` | unchanged |
