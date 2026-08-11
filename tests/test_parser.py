from pathlib import Path

import pytest

from avito_parser.parser import parse_listings, parse_price

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("1 234 567 ₽", 1234567),
        ("3 200 ₽", 3200),
        ("Договорная", None),
        ("Цена не указана", None),
        ("", None),
        (None, None),
        ("0 ₽", None),
    ],
)
def test_parse_price(text, expected):
    assert parse_price(text) == expected


def test_parse_listings_reads_all_unique_cards():
    html = (FIXTURES / "21830S1400.html").read_text(encoding="utf-8")
    listings = parse_listings(html)

    # В фикстуре 7 карточек, одна из них — дубль по data-item-id.
    assert len(listings) == 6
    assert all(item.title and item.url for item in listings)


def test_duplicate_card_with_different_utm_collapses():
    html = (FIXTURES / "21830S1400.html").read_text(encoding="utf-8")
    ids = [item.item_id for item in parse_listings(html)]

    assert ids.count("3211002") == 1


def test_other_regions_block_is_marked():
    html = (FIXTURES / "21830S1400.html").read_text(encoding="utf-8")
    by_id = {item.item_id: item for item in parse_listings(html)}

    assert by_id["3211006"].from_other_regions is True
    assert by_id["3211001"].from_other_regions is False


def test_card_without_price_is_returned_with_none():
    html = (FIXTURES / "21830S1400.html").read_text(encoding="utf-8")
    by_id = {item.item_id: item for item in parse_listings(html)}

    assert by_id["3211004"].price is None


def test_missing_location_does_not_raise():
    html = """
    <div data-marker="item" data-item-id="1">
      <a data-marker="item-title" href="/moskva/x_1">Деталь</a>
      <p data-marker="item-price">100 ₽</p>
    </div>
    """
    listings = parse_listings(html)

    assert len(listings) == 1
    assert listings[0].location == ""
    assert listings[0].price == 100


@pytest.mark.parametrize("html", ["", "<html><body><p>ничего не найдено</p></body></html>"])
def test_empty_or_cardless_html_returns_empty_list(html):
    assert parse_listings(html) == []
