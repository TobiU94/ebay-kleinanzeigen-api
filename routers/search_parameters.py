"""Query parameters shared by the search endpoints."""

from typing import Annotated

from fastapi import Query

from utils.search_url import OfferType, SortOrder

CategoryId = Annotated[
    int | None,
    Query(
        ge=1,
        description=(
            "Kleinanzeigen category ID; only listings from this category and its "
            "subcategories are returned. Valid IDs come from `GET /categories`. "
            "Like the website, an unknown ID returns the search without a "
            "category; the response then has a warning."
        ),
    ),
]

Sort = Annotated[
    SortOrder | None,
    Query(
        description=(
            "Order of the listings. `newest` returns the newest listings first. "
            "`recommended` is the website's default order and the same as leaving "
            "it out. Top listings (`is_top_ad`) may come first and be older, "
            "whatever the order."
        ),
    ),
]

Offers = Annotated[
    OfferType | None,
    Query(
        description=(
            'Type of the listings, "Angebotstyp" on the website. `offers` returns '
            'only offers ("Angebote"), `wanted` only wanted ads ("Gesuche"). '
            "Without it, the results contain both offers and wanted ads."
        ),
    ),
]
