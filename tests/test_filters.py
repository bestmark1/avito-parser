import pytest

from avito_parser.filters import (
    is_in_moscow_region,
    is_new_condition,
    keep_valid,
    select_cheapest,
)
from avito_parser.parser import Listing


def make(price=1000, location="Москва", condition="Состояние: Новое", title="Деталь"):
    return Listing(
        item_id=str(price),
        title=title,
        price=price,
        location=location,
        condition=condition,
        url=f"https://www.avito.ru/x_{price}",
    )


@pytest.mark.parametrize(
    "location", ["Москва", "Химки", "Московская область, Мытищи", "Королёв"]
)
def test_moscow_region_locations_pass(location):
    assert is_in_moscow_region(make(location=location)) is True


@pytest.mark.parametrize("location", ["Санкт-Петербург", "Тула", "Казань"])
def test_other_region_locations_are_rejected(location):
    assert is_in_moscow_region(make(location=location)) is False


def test_card_from_other_regions_block_rejected_even_with_moscow_city():
    listing = make(location="Москва")
    listing.from_other_regions = True

    assert is_in_moscow_region(listing) is False


def test_unknown_city_passes_with_note():
    listing = make(location="Апрелевка")

    assert is_in_moscow_region(listing) is True
    assert listing.notes  # ложное отсечение опаснее пометки в отчёте


def test_used_condition_rejected_even_when_url_filter_applied():
    listing = make(condition="Состояние: Б/у")

    assert is_new_condition(listing, url_filter_applied=True) is False


def test_condition_from_title_marker_is_detected():
    listing = make(condition="", title="Кронштейн КПП б/у, с разбора")

    assert is_new_condition(listing, url_filter_applied=True) is False


def test_silent_card_depends_on_url_filter():
    with_filter = make(condition="")
    without_filter = make(condition="")

    assert is_new_condition(with_filter, url_filter_applied=True) is True
    assert with_filter.condition == "новое (по фильтру поиска)"

    assert is_new_condition(without_filter, url_filter_applied=False) is False
    assert without_filter.notes == ["состояние не подтверждено"]


def test_keep_valid_drops_priceless_used_and_other_region():
    listings = [
        make(price=100),
        make(price=None),
        make(price=200, condition="Состояние: Б/у"),
        make(price=300, location="Санкт-Петербург"),
    ]

    valid = keep_valid(listings, url_filter_applied=True)

    assert [item.price for item in valid] == [100]


def test_select_cheapest_returns_five_sorted():
    listings = [make(price=price) for price in (900, 100, 700, 300, 500, 200, 800, 400)]

    cheapest = select_cheapest(listings)

    assert [item.price for item in cheapest] == [100, 200, 300, 400, 500]


def test_select_cheapest_returns_all_when_fewer_than_limit():
    listings = [make(price=price) for price in (300, 100, 200)]

    assert [item.price for item in select_cheapest(listings)] == [100, 200, 300]
