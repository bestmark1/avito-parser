"""Диагностика: сохранить живую страницу выдачи в fixtures/ и показать разбор.

Нужен в двух случаях:
  * проверить, что парсер видит настоящую разметку Avito, а не только тестовую;
  * обновить фикстуры реальной страницей.

Запуск:
    python tools/save_page.py 21830S1400
    python tools/save_page.py 21830S1400 --page 2
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from avito_parser.fetchers import FIXTURES_DIR, fetch_live  # noqa: E402
from avito_parser.filters import keep_valid  # noqa: E402
from avito_parser.parser import parse_listings  # noqa: E402
from avito_parser.search_url import build_search_url, condition_filter_applied  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Сохранить страницу выдачи и разобрать её.")
    parser.add_argument("article", help="артикул")
    parser.add_argument("--page", type=int, default=1, help="номер страницы выдачи")
    args = parser.parse_args()

    _, url = build_search_url(args.article, args.page)
    print(f"URL: {url}\n")

    result = fetch_live(url)
    if not result.ok:
        print(f"Страницу получить не удалось: {result.error}")
        return 1

    name = f"{args.article}.html" if args.page == 1 else f"{args.article}_p{args.page}.html"
    path = FIXTURES_DIR / name
    path.write_text(result.html, encoding="utf-8")
    print(f"Страница сохранена: {path} ({len(result.html)} символов)\n")

    listings = parse_listings(result.html)
    print(f"Карточек распознано: {len(listings)}")

    valid = keep_valid(listings, condition_filter_applied())
    print(f"Прошло фильтры: {len(valid)}\n")

    for listing in listings[:10]:
        mark = "+" if listing in valid else "-"
        price = listing.price if listing.price is not None else "нет цены"
        print(f"  {mark} {price} | {listing.location or 'город?'} | {listing.title[:60]}")

    if not listings:
        print("Ни одной карточки. Скорее всего, изменилась разметка выдачи —")
        print("посмотрите сохранённый файл и обновите константы MARKER_* в parser.py.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
