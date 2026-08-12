from pathlib import Path

import pytest

from avito_parser import pipeline
from avito_parser.export import ROW_FIELDS
from avito_parser.fetchers import FetchResult

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


@pytest.fixture
def confirmed_condition(monkeypatch):
    """Фикстуры содержат явную метку состояния, URL-фильтр не нужен."""
    monkeypatch.setattr(pipeline.search_url, "CONDITION_NEW_FILTER", "")


def stub_fetch(monkeypatch, pages: dict[int, FetchResult]):
    """Подменить получение страницы; вернуть счётчик вызовов."""
    calls = []

    def fake_fetch(source, article, page, url, fixtures_dir=None):
        calls.append(page)
        return pages.get(page, FetchResult(None, False, "страницы нет"))

    monkeypatch.setattr(pipeline, "_fetch", fake_fetch)
    return calls


def test_fetch_failure_gives_single_error_row(monkeypatch, confirmed_condition):
    stub_fetch(monkeypatch, {1: FetchResult(None, False, "доступ ограничен (HTTP 403)")})

    rows = pipeline.process_article("21830S1400", pipeline.SOURCE_LIVE)

    assert len(rows) == 1
    assert rows[0]["status"] == pipeline.STATUS_ERROR
    assert rows[0]["note"] == "доступ ограничен (HTTP 403)"
    assert rows[0]["price"] is None
    assert rows[0]["rank"] is None


def test_html_without_cards_gives_not_found(monkeypatch, confirmed_condition):
    stub_fetch(monkeypatch, {1: FetchResult("<html><body></body></html>", True)})

    rows = pipeline.process_article("21830S1400", pipeline.SOURCE_LIVE)

    assert len(rows) == 1
    assert rows[0]["status"] == pipeline.STATUS_NOT_FOUND


def test_all_cards_filtered_out_gives_not_found(monkeypatch, confirmed_condition):
    html = """
    <div data-marker="item" data-item-id="1">
      <a data-marker="item-title" href="/spb/x_1">Деталь</a>
      <meta itemprop="price" content="100">
      <div data-marker="item-specific-params">Состояние: Новое</div>
      <div data-marker="item-address">Санкт-Петербург</div>
    </div>
    """
    stub_fetch(monkeypatch, {1: FetchResult(html, True)})

    rows = pipeline.process_article("21830S1400", pipeline.SOURCE_LIVE)

    assert len(rows) == 1
    assert rows[0]["status"] == pipeline.STATUS_NOT_FOUND


def test_second_page_is_pulled_when_first_yields_less_than_five(confirmed_condition):
    rows = pipeline.process_article("21830S1400", pipeline.SOURCE_FIXTURES)

    # 3 подходящих на первой странице + 2 на второй.
    assert len(rows) == 5
    assert [row["price"] for row in rows] == [2850, 3200, 3900, 4500, 5100]
    assert [row["rank"] for row in rows] == [1, 2, 3, 4, 5]


def test_second_page_not_requested_when_first_page_is_enough(
    monkeypatch, confirmed_condition
):
    cards = "".join(
        f"""
        <div data-marker="item" data-item-id="{i}">
          <a data-marker="item-title" href="/moskva/x_{i}">Деталь {i}</a>
          <meta itemprop="price" content="{100 * i}">
          <div data-marker="item-specific-params">Состояние: Новое</div>
          <div data-marker="item-address">Москва</div>
        </div>
        """
        for i in range(1, 8)
    )
    calls = stub_fetch(monkeypatch, {1: FetchResult(cards, True)})

    rows = pipeline.process_article("21830S1400", pipeline.SOURCE_LIVE)

    assert calls == [1]
    assert len(rows) == 5


def test_fewer_than_five_matches_keeps_all(confirmed_condition):
    rows = pipeline.process_article("244203A000", pipeline.SOURCE_FIXTURES)

    assert [row["price"] for row in rows] == [1450, 1890]
    assert [row["rank"] for row in rows] == [1, 2]


def test_rows_have_full_schema_and_shared_timestamp(confirmed_condition):
    rows = pipeline.process_article("21830S1400", pipeline.SOURCE_FIXTURES)

    for row in rows:
        assert set(row) == set(ROW_FIELDS)
        assert row["status"] in (
            pipeline.STATUS_FOUND,
            pipeline.STATUS_NOT_FOUND,
            pipeline.STATUS_ERROR,
        )

    assert len({row["checked_at"] for row in rows}) == 1
