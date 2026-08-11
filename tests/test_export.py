from openpyxl import load_workbook

from avito_parser.export import ROW_FIELDS, write_csv, write_xlsx


def make_row(**overrides):
    row = {field: "" for field in ROW_FIELDS}
    row.update({"price": None, "rank": None})
    row.update(overrides)
    return row


def test_price_is_written_as_number(tmp_path):
    path = tmp_path / "result.xlsx"
    write_xlsx([make_row(article="A1", price=3200, rank=1, status="найдено")], str(path))

    sheet = load_workbook(path).active
    price_column = ROW_FIELDS.index("price") + 1

    assert sheet.cell(row=2, column=price_column).value == 3200
    assert isinstance(sheet.cell(row=2, column=price_column).value, int)


def test_error_row_leaves_numeric_cells_empty(tmp_path):
    path = tmp_path / "result.xlsx"
    write_xlsx([make_row(article="A1", status="ошибка", note="HTTP 403")], str(path))

    sheet = load_workbook(path).active
    price_column = ROW_FIELDS.index("price") + 1
    rank_column = ROW_FIELDS.index("rank") + 1

    assert sheet.cell(row=2, column=price_column).value is None
    assert sheet.cell(row=2, column=rank_column).value is None


def test_empty_rows_produce_header_only(tmp_path):
    path = tmp_path / "result.xlsx"
    write_xlsx([], str(path))

    sheet = load_workbook(path).active

    assert sheet.max_row == 1
    assert sheet.cell(row=1, column=1).value == "Артикул"


def test_csv_is_written_with_bom_for_excel(tmp_path):
    path = tmp_path / "result.csv"
    write_csv([make_row(article="A1", title="Кронштейн КПП", status="найдено")], str(path))

    raw = path.read_bytes()
    text = path.read_text(encoding="utf-8-sig")

    assert raw.startswith(b"\xef\xbb\xbf")
    assert "Кронштейн КПП" in text
    assert "Артикул" in text.splitlines()[0]
