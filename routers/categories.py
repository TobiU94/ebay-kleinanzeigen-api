"""Lists all Kleinanzeigen categories."""

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, HTTPException, Request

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
async def get_categories(request: Request) -> dict[str, Any]:
    """
    List all Kleinanzeigen categories.

    Pick a category by its `path` and pass its `id` as `category_id` to
    `GET /inserate` or `GET /inserate-detailed`. The website lists some
    categories twice, so listings can carry a different category ID than the
    one searched for.
    """
    if not request.app.state.browser_manager:
        raise HTTPException(status_code=503, detail="Service unavailable")

    try:
        category_list = await request.app.state.category_directory.get()
    except CategoryListUnavailable as exc:
        raise HTTPException(
            status_code=503, detail=f"Category list unavailable: {exc}"
        ) from exc

    return {
        "success": True,
        "read_at": category_list.read_at,
        "categories": [asdict(category) for category in category_list.categories],
    }
