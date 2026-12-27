"""Builds the Kleinanzeigen URLs for the structured search endpoints."""

from urllib.parse import urlencode

KLEINANZEIGEN_BASE_URL = "https://www.kleinanzeigen.de"


def build_search_url(
    query: str | None,
    location: str | None,
    radius: int | None,
    min_price: int | None,
    max_price: int | None,
    page: int,
    category_id: int | None = None,
) -> str:
    """Return the URL of one result page for the given search filters."""
    price_path = ""
    if min_price is not None or max_price is not None:
        lower = "" if min_price is None else min_price
        upper = "" if max_price is None else max_price
        price_path = f"/s-preis:{lower}:{upper}"

    filters = {"keywords": query, "locationStr": location, "radius": radius}
    query_string = urlencode({name: value for name, value in filters.items() if value})

    category_path = "" if category_id is None else f"/c{category_id}"

    url = f"{KLEINANZEIGEN_BASE_URL}{price_path}/s-seite:{page}{category_path}"
    return f"{url}?{query_string}" if query_string else url
