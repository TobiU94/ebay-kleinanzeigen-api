# Data Model: Sort Order and Offer Type

**Feature**: [spec.md](spec.md) | **Decisions**: [research.md](research.md)

Nothing is stored, and the response models don't change.

## Request parameters

| Name | Allowed values | Default | Validation |
|---|---|---|---|
| `sort` | `recommended`, `newest` | not set | exact match, otherwise 422 |
| `offer_type` | `offers`, `wanted` | not set | exact match, otherwise 422 |

The two are independent of each other and of all other parameters.

## Search URL

Each option adds one query parameter after the existing ones (`keywords`, `locationStr`, `radius`):

| Option | Added to the Kleinanzeigen URL |
|---|---|
| `sort` not set or `recommended` | nothing |
| `sort=newest` | `sortingField=SORTING_DATE` |
| `offer_type` not set | nothing |
| `offer_type=offers` | `adType=OFFER` |
| `offer_type=wanted` | `adType=WANTED` |

The path (price, page, category) doesn't change. Every page of a search gets the same query parameters.
