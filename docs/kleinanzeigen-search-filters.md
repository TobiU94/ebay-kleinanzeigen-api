# How Kleinanzeigen models search filters

Research for redesigning the search parameters of `GET /inserate` and `GET /inserate-detailed` so they
mirror Kleinanzeigen's own search. All findings are from live requests to kleinanzeigen.de on
2026-12-11 (constitution VII). Counts change over time; what matters is that compared URLs gave the
same count at the same moment.

Sources: the search form and page data on result pages (`/s-pcs/weilburg/gaming-pc/k0c228l14447r50`,
`/s-autos/weilburg/golf/k0c216l14447r50`), redirects of the search form (`/s-suchanfrage.html?…`),
and the filter sidebar (`<details data-filter-section="…">`).

## Summary

Kleinanzeigen has three kinds of filters. Its page data keeps them apart (`keywords`, `categoryId`,
… then `attributeMap`, `nonRangeAttributeMap`, `globalFilters`, `clickableOptions`), and so do its
URLs:

| Kind | What it is | Search form | Website URL | Count |
|---|---|---|---|---|
| **Search fields** | Fixed set, the same everywhere | named fields (`posterType=PRIVATE`) | path parts (`anbieter:privat`) | 11 fields |
| **Attributes** | Defined per category, plus a few global ones | `attributeMap[autos.fuel_s]=diesel` | code part, after `+` (`+autos.fuel_s:diesel`) | open-ended |
| **Equipment options** | Yes/no features, per category | `clickableOptions=autos.abs_b` | `+options:autos.abs_b,…` | open-ended |

Every filter of every kind worked in the URL form `/inserate` already builds, with exactly the
website's count (R3).

## R1. Search fields

The search form on every result page has these fields. Values are case-sensitive; a value
Kleinanzeigen doesn't accept is answered with an error, not ignored (R5).

| Form field | Meaning | Values | Website URL path part | `/inserate` today |
|---|---|---|---|---|
| `keywords` | search term | text | term before code part, `k0` | `query` |
| `categoryId` | category | numeric ID | `c{id}` in code part | — (feature 001) |
| `locationStr` / `locationId` | place | name or postal code / numeric ID | place part, `l{id}` | `location` |
| `radius` | km around place | number | `r{km}` | `radius` |
| `minPrice`, `maxPrice` | price range in € | numbers | `preis:{min}:{max}` | `min_price`, `max_price` |
| `sortingField` | sort order | `RECOMMENDED` (default), `SORTING_DATE`, `PRICE_AMOUNT`, `PRICE_AMOUNT_DESC` | `sortierung:neuste`, `:preis`, `:teuerste` | — |
| `adType` | offers or wanted ads | `OFFER`, `WANTED` | `anzeige:angebote`, `anzeige:gesuche` | — |
| `posterType` | private or commercial seller | `PRIVATE`, `COMMERCIAL` | `anbieter:privat`, `anbieter:gewerblich` | — |
| `buyNowEnabled` | "Direkt kaufen" only | `true` | `direktkaufen:aktiv` | — |
| `shippingCarrier` | parcel service | `DHL`, `HERMES` | `paketdienst:dhl`, `paketdienst:hermes` | — |
| `shipping` | shipping possible | `true` | `versand:ja` | — |

Page number is not a filter (`seite:{n}`, `pageNum`); the API has it as `page`.

The sidebar only offers a field where it applies: the PCs search showed "Direkt kaufen" and
"Paketdienst", the cars search did not.

## R2. Attributes and equipment options

**Attribute names** follow `{namespace}.{name}_{type}`:

- Namespace: the category's (`autos.`, `pcs.`, `wohnwagen_mobile.`) or `global.` for attributes
  several categories share (`global.zustand` condition, `global.farbe` colour).
- Type suffix: `_s` a choice from fixed values, `_i` a numeric range, `_b` yes/no (equipment).

**Forms**, from search-form redirects:

| Kind | Search form | Website URL code part |
|---|---|---|
| choice | `attributeMap[autos.fuel_s]=diesel` | `+autos.fuel_s:diesel` |
| several choices | `attributeMap[autos.marke_s]=volkswagen&attributeMap[autos.marke_s]=audi` | `+autos.marke_s:volkswagen%2Caudi` (also `/volkswagen,audi/` in the path) |
| range | `attributeMap[autos.km_i]=50000&attributeMap[autos.km_i]=150000` | `+autos.km_i:50000%2C150000`; open ends stay empty (`:%2C150000`, `:2015%2C`) |
| global | `attributeMap[global.farbe]=schwarz` | `+global.farbe:schwarz` |
| equipment | `clickableOptions=autos.abs_b&clickableOptions=autos.full_service_history_b` | `+options:autos.abs_b,autos.full_service_history_b` |
| combined | — | `+autos.fuel_s:diesel+global.farbe:schwarz` |

**Discovery**: the filter sidebar of a result page lists the filters that apply to the current
search, with label, value and count:

```
attr.kraftstoffart  [Kraftstoffart]   Benzin → +autos.fuel_s:benzin, Diesel → +autos.fuel_s:diesel, …
attr.kilometerstand [Kilometerstand]  range input attributeMap[autos.km_i]
attr.zustand        [Zustand]         Sehr Gut → +global.zustand:like_new, Gut → :ok, Neu → :new, …
copt.sicherheit     [Sicherheit]      Antiblockiersystem (ABS) → autos.abs_b, Scheckheftgepflegt → …
poster / adtype / buynow / carrier    the search fields of R1
```

PCs (`c228`) offer 2 attributes (`pcs.versand_s`, `global.zustand`); cars (`c216`) offer 14 plus 3
equipment groups. Choice lists are shortened to what occurs in the current results; the category
page without other filters lists them in full (R8).

## R3. Do all filters work in the URL form `/inserate` builds?

Yes. `/inserate` builds `/s-preis:{min}:{max}/s-seite:{n}/c{id}?keywords=…&locationStr=…&radius=…`
(with `c{id}` from feature 001). Search fields can be added as query parameters under their form
names; attributes and equipment are appended to the category part after `+`.

| Filter | Website URL | `/inserate` form | Website | `/inserate` form |
|---|---|---|---|---|
| none ("gaming pc", PCs, Weilburg 50 km) | — | — | 572 | 572 |
| buy directly | `…/direktkaufen:aktiv/…` | `&buyNowEnabled=true` | 103 | 103 |
| parcel service DHL | `…/paketdienst:dhl/…` | `&shippingCarrier=DHL` | 242 | 242 |
| shipping possible | `…/versand:ja/…` | `&shipping=true` | 277 | 277 |
| wanted ads | `…/anzeige:gesuche/…` | `&adType=WANTED` | 8 | 8 |
| private sellers | `…/anbieter:privat/…` | `&posterType=PRIVATE` | 542 | 542 |
| condition "Sehr Gut" | `…+global.zustand:like_new` | `/c228+global.zustand:like_new` | 350 | 350 |
| none ("golf", cars, Weilburg 50 km) | — | — | 2,258 | — |
| 50,000–150,000 km | `…+autos.km_i:50000%2C150000` | `/c216+autos.km_i:50000%2C150000` | 863 | 863 |
| ABS and service history | `…+options:autos.abs_b,…` | `/c216+options:autos.abs_b,…` | 1,068 | 1,068 |
| brand VW or Audi | `…+autos.marke_s:volkswagen%2Caudi` | same after `/c216` | 2,252 | 2,252 |
| diesel and black | `…+autos.fuel_s:diesel+global.farbe:schwarz` | same after `/c216` | 198 | 198 |

Sort order: `sortingField=SORTING_DATE` and `PRICE_AMOUNT_DESC` in the `/inserate` form gave the
same listings in the same order as `sortierung:neuste` and `sortierung:teuerste`, apart from the two
paid top listings at the start, whose order varies between requests.

## R4. Which part of a URL may carry what?

Search fields as path parts (`/s-anbieter:privat/s-seite:1/c228?…`) also worked (542), but query
parameters under the form's own names are simpler and match the search form one to one. Attributes
have no query-parameter form in the URL; they only exist in the code part.

## R5. What happens with wrong values?

| Request | Kleinanzeigen's answer | Silent? |
|---|---|---|
| search field with unknown value (`adType=BOGUS`, `shippingCarrier=dhl`) | HTTP 500 on the result URL, HTTP 400 on the search form | no |
| known attribute, unknown value (`+global.zustand:bogus`) | page without results | no, but looks like "nothing found" |
| attribute from another category (`+autos.marke_s:volkswagen` on PCs) | **ignored**: 572, the unfiltered count | **yes** |
| subcategory's attribute on its parent category (`+pcs.versand_s:ja` on Elektronik `c161`) | **ignored** (R7) | **yes** |
| unknown category ID (`c99999`) | redirect to the search without category (001 research R4) | **yes** |

The silent cases are the risk for an attribute parameter: a misspelled or misplaced attribute name
returns plausible, unfiltered results.

## R6. Ranges with one open end

Work in the `/inserate` form, with an encoded or a plain comma:

| Range | Website URL | `/inserate` form |
|---|---|---|
| up to 150,000 km | 1,065 | 1,065 (`+autos.km_i:%2C150000` and `+autos.km_i:,150000`) |
| first registered 2015 or later | 914 | 914 (`+autos.ez_i:2015%2C`) |

## R7. Is the search field `shipping` the same as a category's shipping attribute?

No, they are separate filters that almost overlap. Every category has its own shipping attribute,
and its namespace can't be derived from the category's URL name:

| Category | Shipping attribute | none | `shipping=true` | attribute `:ja` |
|---|---|---|---|---|
| PC-Zubehör `c225` | `pc_zubehoer_software.versand_s` | 571,948 | 435,646 | 435,648 |
| Handy `c173` | `handy_telekom.versand_s` | 193,662 | 145,068 | 145,074 |
| Damenbekleidung `c154` | `kleidung_damen.versand_s` | 4,786,417 | 4,485,875 | 4,485,879 |
| Fahrräder `c217` | `fahrraeder.versand_s` | 810,878 | 353,678 | 353,679 |
| Bücher `c76` | `buecher_zeitschriften.versand_s` | 2,436,826 | 2,163,014 | 2,163,014 |

Requested alternately (attribute, field, attribute, field), the difference stayed the same, so it is
not timing: the attribute finds 0–6 listings more. `shipping=true` also works without a category
(41,201,311 of 57,681,124) and in parent categories, which show it as a sidebar section `ship`;
the PCs attribute on the parent category Elektronik (`c161`) is silently ignored.

## R8. Is there a machine-readable list of a category's filters?

Yes, in the page data of the category's result page. Each result page carries the sidebar as
structured data (`attributeMenus`): per attribute its label, whether it is a range
(`rangeField`), whether the website offers single or multiple choice (`singleValueSelection`), and
its values with label, URL code and count. Range attributes and equipment options are in the
page's form fields (`attributeMap[autos.km_i]`, `clickableOptions` checkboxes with labels).

The values only cover what occurs in the current results: the cars search for "Golf" near Weilburg
listed 2 brands, the category page `/s-autos/c216` without search term or place listed all of them:

| `/s-autos/c216` | Count |
|---|---|
| choice attributes | 10 (brand: 65 values, fuel: 7, body type: 8, colour: 14, …) |
| range attributes | 4 (`autos.km_i`, `autos.ez_i`, `autos.power_i`, `autos.tuevy_i`) |
| equipment options | 15 |

So one request for a category's page without other filters returns everything that can be
filtered in it, with Kleinanzeigen's labels and codes. Values with no listings at all may be
missing. `singleValueSelection` only describes the website's sidebar: two brands at once
(`volkswagen,audi`) worked although brand is marked single-choice (R3).

The page also references `/s-kategorien.json`, an internal endpoint the website uses to expand the
category menu. It answered every tried parameter combination with HTTP 400 and isn't needed: the
category tree is in the same page data (`categoryMenu`).
