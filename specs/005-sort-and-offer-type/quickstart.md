# Quickstart: Validate Sort Order and Offer Type

**Feature**: [spec.md](spec.md) | **Contract**: [contracts/search-endpoints.md](contracts/search-endpoints.md)

Run everything in the devcontainer (see [CONTRIBUTING.md](../../CONTRIBUTING.md)).

## 1. Offline tests

```sh
uv run pytest -q
```

Expected: all tests pass, including the unchanged ones that pin today's URLs.

## 2. Live checks

Start the API with `uv run uvicorn main:app --port 8000`, then run the automated checks:

```sh
uv run pytest -q -m integration tests/test_sort_and_offer_live.py
```

By hand, wait a few seconds between requests and send the ones being compared directly after each other. **PC search** means `query=Gaming%20PC&category_id=228&location=Weilburg&radius=200&max_price=600`.

| # | Request | Expected | Covers |
|---|---|---|---|
| 1 | `GET /inserate?query=golf&category_id=216&location=Weilburg&radius=50`, without and with `sort=newest` | The order differs. With `newest`, `published_at` descends, apart from listings with `is_top_ad`. If the order is the same, use another search. | SC-001 |
| 2 | PC search with `sort=newest&page_count=2` | `published_at` descends across both pages, apart from top listings. | SC-001 |
| 3 | PC search, without and with `offer_type=offers` | `total_results` is lower with the option and matches the website (section 3). | SC-002 |
| 4 | Take a listing from the website's wanted-ads URL (section 3) with `POST /inserate-by-url`. Search for its exact title in category 228, without and with `offer_type=offers`. | Without the option, the wanted ad is in the results; with it, it's gone. If the title search doesn't find the ad, use the next one from the list. | SC-003 |
| 5 | PC search without `max_price`, with both options | Has listings with an empty `price`, if the website shows any. | Story 2, scenario 5 |
| 6 | PC search with `category_id=99999` and both options | `200` with the warning about the category. | SC-004 |
| 7 | `sort=cheapest`, `sort=`, `offer_type=wanted` | `422` with the allowed values. | SC-005 |
| 8 | Requests 1, 3 and 7 on `GET /inserate-detailed` | Same outcomes; listings are under `data`. | FR-001, FR-003 |

## 3. Compare with the website

- Offers: `https://www.kleinanzeigen.de/s-pcs/weilburg/anzeige:angebote/preis::600/gaming-pc/k0c228l14447r200`
- Wanted ads: `https://www.kleinanzeigen.de/s-pcs/weilburg/anzeige:gesuche/preis::600/gaming-pc/k0c228l14447r200`

The "… von N" count of the offers page must match `total_results` of request 3 when loaded at the same moment. Record the date, URLs and results in [research.md](research.md).
