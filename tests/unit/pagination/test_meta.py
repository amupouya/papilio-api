import pytest

from papilio_api.pagination import PagerMeta


@pytest.mark.parametrize(
    ("page", "total", "expected"),
    [
        (1, 0, PagerMeta(0, 0, False, False)),
        (1, 41, PagerMeta(41, 3, False, True)),
        (3, 41, PagerMeta(41, 3, True, False)),
        (4, 41, PagerMeta(41, 3, True, False)),
        (5, 41, PagerMeta(41, 3, False, False)),
    ],
)
def test_from_total_reports_existing_adjacent_pages(
    page: int, total: int, expected: PagerMeta
) -> None:
    assert PagerMeta.from_total(page=page, per_page=20, total=total) == expected


@pytest.mark.parametrize(
    ("page", "per_page", "total", "field"),
    [(0, 20, 1, "page"), (1, 0, 1, "per_page"), (1, 20, -1, "total")],
)
def test_from_total_rejects_bad_input(page: int, per_page: int, total: int, field: str) -> None:
    with pytest.raises(ValueError, match=rf"^{field} must be "):
        PagerMeta.from_total(page=page, per_page=per_page, total=total)
