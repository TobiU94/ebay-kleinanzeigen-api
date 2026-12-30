# Contract: Search endpoints with sort order and offer type

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Only the changes are listed. Other parameters and the response format stay as they are.

## `GET /inserate` and `GET /inserate-detailed`

### New query parameters

| Name | Required | Values | Description |
|---|---|---|---|
| `sort` | no | `recommended`, `newest` | Order of the listings. `newest` is Kleinanzeigen's newest-first order. `recommended` is the website's default and the same as leaving it out. |
| `offer_type` | no | `offers`, `wanted` | `offers` returns only offers ("Angebote"), `wanted` only wanted ads ("Gesuche"). Without it, both are returned. |

### Behaviour

| Request | Response |
|---|---|
| Neither option | Same as before (FR-006). |
| `sort=newest` | `200`; listings in descending order of publication on every page. Top listings (`is_top_ad`) may come first and be older (FR-008). |
| `offer_type=offers` | `200`; no wanted ads. `total_results` counts offers only. |
| `offer_type=wanted` | `200`; only wanted ads. `total_results` counts wanted ads only. |
| Both, with any other filters | `200`; everything applies together, on every page (FR-004, FR-005). |
| Both, with an unknown `category_id` | `200`; both apply, and the response has the existing warning (FR-010). |
| `sort=cheapest`, `sort=Newest`, `sort=`, `offer_type=all` | `422`; the message names the allowed values. Nothing is requested from Kleinanzeigen (FR-007). |

Kleinanzeigen decides what a wanted ad is, by how the seller posted it. A "Suche ..." posted as an offer is still returned.

### Example

```
GET /inserate?query=Gaming%20PC&category_id=228&location=Weilburg&radius=200&max_price=600&sort=newest&offer_type=offers
```

Kleinanzeigen URL for page 1:

```
https://www.kleinanzeigen.de/s-preis::600/s-seite:1/c228?keywords=Gaming+PC&locationStr=Weilburg&radius=200&sortingField=SORTING_DATE&adType=OFFER
```

### Notes for clients

- Versions before `v0.4.0` ignore both parameters without an error. Pin a version that has them.
- A client that loads pages in separate requests can get a listing twice when new ones appear in between, and has to remove repeats itself.
