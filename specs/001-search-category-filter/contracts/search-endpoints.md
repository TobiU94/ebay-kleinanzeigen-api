# Contract: Search endpoints with category filter

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Only the changes are listed. Everything else about these endpoints (other parameters, response shape) stays as it is.

## `GET /inserate` and `GET /inserate-detailed`

### New query parameter

| Name | Type | Required | Rules | Description |
|---|---|---|---|---|
| `category_id` | integer | no | ≥ 1 | Kleinanzeigen category ID, as in the website's search URLs (`…/c228`). Only listings from this category and its subcategories are returned. |

### Behaviour

| Request | Response |
|---|---|
| `category_id` omitted | Identical to today (FR-003). |
| `category_id=228` | `200`, same response shape as today; every listing is from category 228 or one of its subcategories. |
| `category_id=228` with `query`, `location`, `radius`, `min_price`, `max_price` | `200`; all filters apply together, on every page (FR-004, FR-005). |
| `category_id=99999` (well-formed, unknown to Kleinanzeigen) | `200`; the listings Kleinanzeigen shows for the same search without the category. No error, no warning (FR-009). |
| `category_id=abc`, `0` or `-5` | `422` with the framework's standard validation body naming `category_id` (FR-008). |

Both endpoints behave identically for `category_id` (FR-011).

### Example

```
GET /inserate?query=Gaming%20PC&category_id=228&location=Weilburg&radius=200&max_price=600&page_count=2
```

Kleinanzeigen URL fetched for page 2:

```
https://www.kleinanzeigen.de/s-preis::600/s-seite:2/c228?keywords=Gaming+PC&locationStr=Weilburg&radius=200
```

## `POST /convert-url`

### Changed response

`category_id` moves from `unmapped` into `inserate_params`, so the result can be sent straight to `GET /inserate`.

```json
// request
{"url": "https://www.kleinanzeigen.de/s-pcs/preis::600/gaming-pc/k0c228"}

// response
{
  "inserate_params": {"query": "gaming-pc", "max_price": 600, "category_id": 228, "page": 1, "page_count": 1},
  "unmapped": {"category_slug": "s-pcs"}
}
```

This is a visible change for anyone reading `unmapped.category_id`; it goes into the README changelog.
