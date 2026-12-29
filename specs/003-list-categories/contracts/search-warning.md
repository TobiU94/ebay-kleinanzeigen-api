# Contract: Warning about an unknown category

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Applies to `GET /inserate` and `GET /inserate-detailed`, not to `POST /inserate-by-url` (spec, Assumptions). Parameters and listings stay as they are. This replaces "No error, no warning" for unknown IDs in the [contract of feature 001](../../001-search-category-filter/contracts/search-endpoints.md).

| Request | `warnings` |
|---|---|
| no `category_id` | no category warning; the category list isn't read |
| `category_id` in the list | no category warning |
| `category_id` not in the list | contains the message below, also when there are no listings |
| any `category_id`, no list available | no category warning |

Message:

```text
Category ID 99999 is not in the current category list. Kleinanzeigen probably ignored it, so the results may come from all categories. See GET /categories for valid IDs.
```

- `warnings` is left out when there are none, as today. It is a new field on `GET /inserate-detailed`.
- On `GET /inserate`, `warnings` can also hold messages about slow or failed pages. The category message comes first.
- `warning_summary` doesn't count the category message.
- The status stays `200`.
