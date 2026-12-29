"""Query parameters shared by the search endpoints."""

from typing import Annotated

from fastapi import Query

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
