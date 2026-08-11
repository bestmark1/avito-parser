"""Схема итоговой таблицы и выгрузка в xlsx и csv."""

import csv

from openpyxl import Workbook

# Порядок колонок и их заголовки в отчёте.
ROW_FIELDS = (
    "article",
    "query",
    "title",
    "price",
    "location",
    "condition",
    "url",
    "rank",
    "checked_at",
    "status",
    "note",
)

HEADERS = {
    "article": "Артикул",
    "query": "Поисковый запрос",
    "title": "Заголовок",
    "price": "Цена",
    "location": "Город / регион",
    "condition": "Состояние",
    "url": "Ссылка",
    "rank": "Место по цене",
    "checked_at": "Дата и время проверки",
    "status": "Статус",
    "note": "Примечание",
}

COLUMN_WIDTHS = {
    "article": 14,
    "query": 16,
    "title": 52,
    "price": 12,
    "location": 24,
    "condition": 26,
    "url": 58,
    "rank": 14,
    "checked_at": 21,
    "status": 12,
    "note": 44,
}

# Числовые колонки: в xlsx они должны попасть числами, а не строками.
NUMERIC_FIELDS = ("price", "rank")


def write_xlsx(rows: list[dict], path: str) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Объявления"

    sheet.append([HEADERS[field] for field in ROW_FIELDS])
    sheet.freeze_panes = "A2"

    for index, field in enumerate(ROW_FIELDS, start=1):
        sheet.column_dimensions[sheet.cell(row=1, column=index).column_letter].width = (
            COLUMN_WIDTHS[field]
        )

    for row in rows:
        sheet.append([_cell_value(row, field) for field in ROW_FIELDS])

    workbook.save(path)


def write_csv(rows: list[dict], path: str) -> None:
    # utf-8-sig — иначе Excel открывает кириллицу как крякозябры.
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow([HEADERS[field] for field in ROW_FIELDS])
        for row in rows:
            writer.writerow([_csv_value(row, field) for field in ROW_FIELDS])


def _cell_value(row: dict, field: str):
    """Для xlsx: пустая ячейка вместо пустой строки, иначе колонка станет текстовой."""
    value = row.get(field)
    if field in NUMERIC_FIELDS:
        return value if isinstance(value, int) else None
    return value if value else ""


def _csv_value(row: dict, field: str) -> str:
    value = row.get(field)
    return "" if value is None else str(value)
