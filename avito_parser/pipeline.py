"""Конвейер обработки одного артикула: URL → HTML → карточки → строки отчёта."""

import time
from datetime import datetime

from . import filters, parser, search_url
from .fetchers import fetch_fixture, fetch_live

SOURCE_LIVE = "live"
SOURCE_FIXTURES = "fixtures"

STATUS_FOUND = "найдено"
STATUS_NOT_FOUND = "не найдено"
STATUS_ERROR = "ошибка"

MAX_PAGES = 2


def process_article(
    article: str, source: str, delay: float = 0.0, fixtures_dir=None
) -> list[dict]:
    """Вернуть строки отчёта по одному артикулу.

    Всегда возвращает хотя бы одну строку: найденные объявления либо
    строку со статусом «не найдено» или «ошибка».
    """
    checked_at = datetime.now().isoformat(sep=" ", timespec="seconds")
    query, _ = search_url.build_search_url(article)
    url_filter_applied = search_url.condition_filter_applied()

    valid: list[parser.Listing] = []
    seen_ids: set[str] = set()

    for page in range(1, MAX_PAGES + 1):
        if len(valid) >= filters.LIMIT:
            break

        query, page_url = search_url.build_search_url(article, page)
        result = _fetch(source, article, page, page_url, fixtures_dir)

        if not result.ok:
            if page == 1:
                return [_status_row(article, query, checked_at, STATUS_ERROR, result.error)]
            break

        listings = parser.parse_listings(result.html)
        page_valid = filters.keep_valid(listings, url_filter_applied)

        for listing in page_valid:
            key = listing.item_id or listing.url
            if key in seen_ids:
                continue
            seen_ids.add(key)
            valid.append(listing)

        if delay and page < MAX_PAGES:
            time.sleep(delay)

    if not valid:
        return [_status_row(article, query, checked_at, STATUS_NOT_FOUND, "")]

    cheapest = filters.select_cheapest(valid)
    return [
        _listing_row(article, query, checked_at, listing, rank)
        for rank, listing in enumerate(cheapest, start=1)
    ]


def _fetch(source: str, article: str, page: int, url: str, fixtures_dir=None):
    if source == SOURCE_FIXTURES:
        return fetch_fixture(article, page, fixtures_dir)
    return fetch_live(url)


def _listing_row(
    article: str, query: str, checked_at: str, listing: parser.Listing, rank: int
) -> dict:
    return {
        "article": article,
        "query": query,
        "title": listing.title,
        "price": listing.price,
        "location": listing.location,
        "condition": listing.condition,
        "url": listing.url,
        "rank": rank,
        "checked_at": checked_at,
        "status": STATUS_FOUND,
        "note": "; ".join(listing.notes),
    }


def _status_row(article: str, query: str, checked_at: str, status: str, note: str) -> dict:
    return {
        "article": article,
        "query": query,
        "title": "",
        "price": None,
        "location": "",
        "condition": "",
        "url": "",
        "rank": None,
        "checked_at": checked_at,
        "status": status,
        "note": note or "",
    }
