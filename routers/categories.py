"""Lists all Kleinanzeigen categories."""

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request

from schemas import CategoriesResponse, ErrorResponse
from utils.category_list import CategoryListUnavailable

router = APIRouter()


@router.get(
    "/categories",
    response_model=CategoriesResponse,
    responses={
        503: {
            "model": ErrorResponse,
            "description": "Category list unavailable or browser manager not initialized",
        },
    },
)
async def get_categories(
    request: Request,
    refresh: bool = Query(
        False,
        description=(
            "For testing: read the list from Kleinanzeigen now instead of using "
            "the one kept for 24 hours. Fails with 503 if that isn't possible, "
            "even if there is an older list."
        ),
    ),
) -> dict[str, Any]:
    """
    List all Kleinanzeigen categories.

    Pick a category by its `path` and pass its `id` as `category_id` to
    `GET /inserate` or `GET /inserate-detailed`. The website lists some
    categories twice, so listings can carry a different category ID than the
    one searched for.
    """
    if not request.app.state.browser_manager:
        raise HTTPException(status_code=503, detail="Service unavailable")

    directory = request.app.state.category_directory
    try:
        category_list = await (directory.refresh() if refresh else directory.get())
    except CategoryListUnavailable as exc:
        raise HTTPException(
            status_code=503, detail=f"Category list unavailable: {exc}"
        ) from exc

    return {
        "success": True,
        "read_at": category_list.read_at,
        "categories": [asdict(category) for category in category_list.categories],
    }
