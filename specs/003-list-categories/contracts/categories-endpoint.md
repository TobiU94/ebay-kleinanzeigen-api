# Contract: `GET /categories`

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

| Parameter | Type | Default | Description |
|---|---|---|---|
| `refresh` | boolean | `false` | `true` reads the list from Kleinanzeigen for this request, however old the last list or failure is. There is no limit on how often. |

## `200`

```json
{
  "success": true,
  "read_at": "2026-12-27T20:30:00Z",
  "categories": [
    {"id": 161, "name": "Elektronik", "parent_id": null, "path": "Elektronik"},
    {"id": 228, "name": "PCs", "parent_id": 161, "path": "Elektronik > PCs"}
  ]
}
```

(Shortened; the full list had 164 entries on 2026-12-27.)

- `parent_id` is always present, and null for top-level categories.
- The order is the website's, each subcategory after its parent.
- `read_at` can be more than 24 hours ago if Kleinanzeigen's overview can't be read at the moment.

## `503`

There is no list, and the overview can't be read (or couldn't less than 5 minutes ago). With `refresh=true`, also when there is an older list but this read failed; requests without `refresh` still get that list. `detail` names the reason, which the endpoint puts after "Category list unavailable: ":

```json
{"detail": "Category list unavailable: Kleinanzeigen answered with HTTP 403"}
```

The endpoint also answers 503 if the browser isn't running, like the other endpoints.
