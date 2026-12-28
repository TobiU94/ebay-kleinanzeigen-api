"""
Offline tests for building the category list from the entries of the overview.

Run with:
  pytest tests/test_category_list.py -v
"""

import pytest

from utils.category_list import (
    Category,
    CategoryListUnavailable,
    OverviewEntry,
    OverviewGroup,
    build_categories,
)

ELEKTRONIK = OverviewEntry("/s-multimedia-elektronik/c161", "Elektronik")
PCS = OverviewEntry("/s-pcs/c228", "PCs")
AUDIO = OverviewEntry("/s-audio-hifi/c172", "Audio & Hifi")
NEIGHBOURS = OverviewEntry("/s-nachbarschaftshilfe/c400", "Nachbarschaftshilfe")
NEIGHBOURS_SUB = OverviewEntry("/s-nachbarschaftshilfe/c401", "Nachbarschaftshilfe")


def test_categories_have_id_name_parent_and_path_in_website_order():
    groups = [
        OverviewGroup(ELEKTRONIK, [PCS, AUDIO]),
        OverviewGroup(NEIGHBOURS, [NEIGHBOURS_SUB]),
    ]

    assert build_categories(groups) == [
        Category(161, "Elektronik", None, "Elektronik"),
        Category(228, "PCs", 161, "Elektronik > PCs"),
        Category(172, "Audio & Hifi", 161, "Elektronik > Audio & Hifi"),
        Category(400, "Nachbarschaftshilfe", None, "Nachbarschaftshilfe"),
        Category(
            401, "Nachbarschaftshilfe", 400, "Nachbarschaftshilfe > Nachbarschaftshilfe"
        ),
    ]


@pytest.mark.parametrize(
    ("groups", "reason"),
    [
        pytest.param([], "no categories", id="empty"),
        pytest.param(
            [OverviewGroup(ELEKTRONIK, [OverviewEntry(None, "PCs")])],
            "'PCs' has no ID",
            id="no link",
        ),
        pytest.param(
            [OverviewGroup(ELEKTRONIK, [OverviewEntry("/s-pcs", "PCs")])],
            "'PCs' has no ID",
            id="link without ID",
        ),
        pytest.param(
            [OverviewGroup(ELEKTRONIK, [OverviewEntry("/s-pcs/c0", "PCs")])],
            "'PCs' has no ID",
            id="ID the search rejects",
        ),
        pytest.param(
            [OverviewGroup(OverviewEntry(None, None), [PCS])],
            "has no ID",
            id="top-level category missing",
        ),
        pytest.param(
            [OverviewGroup(ELEKTRONIK, [OverviewEntry("/s-pcs/c228", None)])],
            "228 has no name",
            id="no name",
        ),
        pytest.param(
            [OverviewGroup(ELEKTRONIK, [OverviewEntry("/s-pcs/c228", "")])],
            "228 has no name",
            id="empty name",
        ),
        pytest.param(
            [OverviewGroup(ELEKTRONIK, [PCS, OverviewEntry("/s-x/c228", "X")])],
            "ID 228 occurs twice",
            id="ID twice",
        ),
        pytest.param(
            [OverviewGroup(ELEKTRONIK, [PCS, OverviewEntry("/s-x/c229", "PCs")])],
            "'Elektronik > PCs' occurs twice",
            id="path twice",
        ),
        pytest.param(
            [OverviewGroup(ELEKTRONIK, [PCS]), OverviewGroup(NEIGHBOURS, [])],
            "'Nachbarschaftshilfe' has no subcategories",
            id="no subcategories",
        ),
    ],
)
def test_incomplete_list_is_rejected_with_a_reason(groups, reason):
    with pytest.raises(CategoryListUnavailable, match=reason):
        build_categories(groups)
