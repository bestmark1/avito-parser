"""CLI: чтение списка артикулов, обход, выгрузка отчёта."""

import argparse
import sys
import time
from pathlib import Path

from . import search_url
from .export import write_csv, write_xlsx
from .pipeline import SOURCE_FIXTURES, SOURCE_LIVE, STATUS_ERROR, process_article

# Артикулы из задания: используются, если файла со списком нет.
DEFAULT_ARTICLES = ["21830S1400", "244203A000"]

OUTPUT_BASENAME = "result"


def read_articles(path: str) -> list[str]:
    """Прочитать артикулы: по одному в строке, # — комментарий."""
    file_path = Path(path)
    if not file_path.exists():
        print(f"Файл {path} не найден, беру артикулы по умолчанию.", file=sys.stderr)
        return list(DEFAULT_ARTICLES)

    articles = []
    for line in file_path.read_text(encoding="utf-8").splitlines():
        cleaned = line.split("#")[0].strip()
        if cleaned:
            articles.append(cleaned)
    return articles or list(DEFAULT_ARTICLES)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="avito_parser",
        description="Поиск объявлений Avito по артикулам: новое, Москва и МО, топ-5 по цене.",
    )
    parser.add_argument(
        "--articles", default="articles.txt", help="файл со списком артикулов"
    )
    parser.add_argument(
        "--source",
        choices=[SOURCE_LIVE, SOURCE_FIXTURES],
        default=SOURCE_LIVE,
        help="источник данных: живой запрос или сохранённые HTML из fixtures/",
    )
    parser.add_argument(
        "--delay", type=float, default=2.0, help="пауза между запросами, секунд"
    )
    args = parser.parse_args(argv)

    if not search_url.condition_filter_applied():
        print(
            "Внимание: URL-фильтр «только новое» не задан "
            "(search_url.CONDITION_NEW_FILTER пуст). Объявления без явной метки "
            "состояния в отчёт не попадут — см. README.",
            file=sys.stderr,
        )

    articles = read_articles(args.articles)
    rows = []

    for index, article in enumerate(articles):
        print(f"[{index + 1}/{len(articles)}] {article}", file=sys.stderr)
        article_rows = process_article(article, args.source, args.delay)
        rows.extend(article_rows)

        for row in article_rows:
            if row["status"] == STATUS_ERROR:
                print(f"  {row['note']}", file=sys.stderr)

        if args.delay and index < len(articles) - 1:
            time.sleep(args.delay)

    write_xlsx(rows, f"{OUTPUT_BASENAME}.xlsx")
    write_csv(rows, f"{OUTPUT_BASENAME}.csv")
    print(
        f"Готово: {len(rows)} строк в {OUTPUT_BASENAME}.xlsx и {OUTPUT_BASENAME}.csv",
        file=sys.stderr,
    )

    if args.source == SOURCE_LIVE and any(r["status"] == STATUS_ERROR for r in rows):
        print(
            "Часть страниц получить не удалось. Повторите запуск на сохранённых "
            "страницах: python -m avito_parser --source fixtures",
            file=sys.stderr,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
