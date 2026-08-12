import requests

from avito_parser import fetchers


class FakeResponse:
    def __init__(self, status_code=200, text="<html></html>"):
        self.status_code = status_code
        self.text = text


def test_http_403_returns_error_without_raising(monkeypatch):
    monkeypatch.setattr(
        fetchers.requests, "get", lambda *a, **kw: FakeResponse(status_code=403)
    )

    result = fetchers.fetch_live("https://www.avito.ru/x")

    assert result.ok is False
    assert "403" in result.error


def test_timeout_is_retried_then_reported(monkeypatch):
    calls = []

    def always_timeout(*args, **kwargs):
        calls.append(1)
        raise requests.Timeout()

    monkeypatch.setattr(fetchers.requests, "get", always_timeout)
    monkeypatch.setattr(fetchers.time, "sleep", lambda seconds: None)

    result = fetchers.fetch_live("https://www.avito.ru/x")

    assert len(calls) == 2
    assert result.ok is False
    assert "время ожидания" in result.error


def test_check_page_with_status_200_is_treated_as_block(monkeypatch):
    html = "<html><body><h1>Доступ ограничен: проблема с IP</h1></body></html>"
    monkeypatch.setattr(fetchers.requests, "get", lambda *a, **kw: FakeResponse(text=html))

    result = fetchers.fetch_live("https://www.avito.ru/x")

    assert result.ok is False
    assert result.error == "страница проверки Avito"


def test_successful_response_returns_html(monkeypatch):
    html = "<html><body>выдача</body></html>"
    monkeypatch.setattr(fetchers.requests, "get", lambda *a, **kw: FakeResponse(text=html))

    result = fetchers.fetch_live("https://www.avito.ru/x")

    assert result.ok is True
    assert result.html == html


def test_existing_fixture_is_read():
    result = fetchers.fetch_fixture("21830S1400")

    assert result.ok is True
    assert 'data-marker="item"' in result.html


def test_missing_fixture_returns_error():
    result = fetchers.fetch_fixture("НЕТ_ТАКОГО_АРТИКУЛА")

    assert result.ok is False
    assert result.error


def test_saved_page_found_by_article_in_arbitrary_filename(tmp_path):
    """Страницы, сохранённые кем-то другим, читаются без переименования."""
    source = fetchers.FIXTURES_DIR / "21830S1400.html"
    (tmp_path / "Кронштейн КПП 21830S1400 — Авито.html").write_text(
        source.read_text(encoding="utf-8"), encoding="utf-8"
    )

    result = fetchers.fetch_fixture("21830S1400", fixtures_dir=tmp_path)

    assert result.ok is True
    assert 'data-marker="item"' in result.html


def test_expected_filename_wins_over_loose_match(tmp_path):
    (tmp_path / "21830S1400.html").write_text("<b>точное имя</b>", encoding="utf-8")
    (tmp_path / "копия 21830S1400.html").write_text("<b>копия</b>", encoding="utf-8")

    result = fetchers.fetch_fixture("21830S1400", fixtures_dir=tmp_path)

    assert "точное имя" in result.html


def test_missing_directory_reported_without_raising(tmp_path):
    result = fetchers.fetch_fixture("21830S1400", fixtures_dir=tmp_path / "нет_такого")

    assert result.ok is False
    assert "не найден" in result.error
