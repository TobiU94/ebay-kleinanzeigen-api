"""Warns about a category ID that Kleinanzeigen doesn't know."""

from utils.category_directory import CategoryDirectory
from utils.category_list import CategoryListUnavailable


async def unknown_category_warning(
    directory: CategoryDirectory, category_id: int | None
) -> str | None:
    """Return a warning if the ID isn't in the category list, otherwise None.

    Without a list the ID can't be checked, so there is no warning either.
    """
    if category_id is None:
        return None
    try:
        category_list = await directory.get()
    except CategoryListUnavailable:
        # The directory has already logged the reason.
        return None

    if any(category.id == category_id for category in category_list.categories):
        return None
    return (
        f"Category ID {category_id} is not in the current category list. "
        "Kleinanzeigen probably ignored it, so the results may come from all "
        "categories. See GET /categories for valid IDs."
    )
