"""Query parameters shared by the search endpoints."""

from typing import Annotated

from fastapi import Query

CategoryId = Annotated[
    int | None,
    Query(
        ge=1,
        description=(
            "Kleinanzeigen category ID; only listings from this category and its "
            "subcategories are returned. To find it, pick the category on the "
            "website and read the number after `c` in the last part of the URL "
            "(e.g. `228` in `k0c228l14447r200`). Like the website, an unknown ID "
            "returns the search without a category."
        ),
    ),
]
