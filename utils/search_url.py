"""Builds the Kleinanzeigen URLs for the structured search endpoints."""

from typing import Literal
from urllib.parse import urlencode

KLEINANZEIGEN_BASE_URL = "https://www.kleinanzeigen.de"

SortOrder = Literal["recommended", "newest"]
OfferType = Literal["offers", "wanted"]

# Kleinanzeigen's own names, from its search form
SORT_PARAMETER = "sortingField"
NEWEST_FIRST = "SORTING_DATE"
OFFER_TYPE_PARAMETER = "adType"
OFFER_TYPES: dict[OfferType | None, str] = {"offers": "OFFER", "wanted": "WANTED"}


def build_search_url(
    query: str | None,
    location: str | None,
    radius: int | None,
    min_price: int | None,
    max_price: int | None,
    page: int,
    category_id: int | None = None,
    sort: SortOrder | None = None,
    offer_type: OfferType | None = None,
) -> str:
    """Return the URL of one result page for the given search filters."""
    price_path = ""
    if min_price is not None or max_price is not None:
        lower = "" if min_price is None else min_price
        upper = "" if max_price is None else max_price
        price_path = f"/s-preis:{lower}:{upper}"

    filters = {
        "keywords": query,
        "locationStr": location,
        "radius": radius,
        # "recommended" is the website's default, which differs between categories.
        SORT_PARAMETER: NEWEST_FIRST if sort == "newest" else None,
        OFFER_TYPE_PARAMETER: OFFER_TYPES.get(offer_type),
    }
    query_string = urlencode({name: value for name, value in filters.items() if value})

    category_path = "" if category_id is None else f"/c{category_id}"

    url = f"{KLEINANZEIGEN_BASE_URL}{price_path}/s-seite:{page}{category_path}"
    return f"{url}?{query_string}" if query_string else url
