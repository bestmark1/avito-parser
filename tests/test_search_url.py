from avito_parser import search_url


def test_url_contains_region_query_and_sort():
    query, url = search_url.build_search_url("21830S1400")

    assert query == "21830S1400"
    assert "/moskva_i_mo/" in url
    assert "q=21830S1400" in url
    assert f"s={search_url.SORT_PRICE_ASC}" in url


def test_condition_filter_absent_when_constant_is_empty(monkeypatch):
    monkeypatch.setattr(search_url, "CONDITION_NEW_FILTER", "")
    _, url = search_url.build_search_url("21830S1400")

    assert "f=" not in url
    assert search_url.condition_filter_applied() is False


def test_condition_filter_present_when_constant_is_set(monkeypatch):
    monkeypatch.setattr(search_url, "CONDITION_NEW_FILTER", "ABC123")
    _, url = search_url.build_search_url("21830S1400")

    assert "f=ABC123" in url
    assert search_url.condition_filter_applied() is True


def test_page_parameter_added_only_from_second_page():
    _, first = search_url.build_search_url("21830S1400", page=1)
    _, second = search_url.build_search_url("21830S1400", page=2)

    assert "p=" not in first
    assert "p=2" in second
