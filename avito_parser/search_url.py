"""Построение поисковых URL Avito.

Здесь в одном месте заданы все три условия поиска из задания:
регион, состояние товара и сортировка по цене.
"""

from urllib.parse import urlencode

BASE_URL = "https://www.avito.ru"

# УСЛОВИЕ 1 — регион: Москва и Московская область.
# Avito кодирует регион сегментом пути, а не query-параметром.
REGION_SLUG = "moskva_i_mo"

# Категория «Запчасти и аксессуары»: сужает выдачу до релевантной.
CATEGORY_SLUG = "zapchasti_i_aksessuary"

# УСЛОВИЕ 2 — сортировка по возрастанию цены.
# Avito передаёт сортировку query-параметром s, значение 1 — «Дешевле».
SORT_PRICE_ASC = "1"

# УСЛОВИЕ 3 — состояние товара: только новое.
# Avito кодирует фильтры выдачи непрозрачным параметром f=... Его значение
# зависит от категории и публично не документировано, поэтому его копируют
# из адресной строки браузера, вручную поставив галочку «Новое» в фильтрах.
#
# Пустая строка означает «фильтр не применён». В этом случае состояние
# проверяется только по карточке объявления, а объявления без явной метки
# состояния в результат не попадают (см. filters.is_new_condition).
CONDITION_NEW_FILTER = "ASgBAgICAkTQtw3ShTOwsxT~oY8D"


def build_search_url(article: str, page: int = 1) -> tuple[str, str]:
    """Вернуть пару (поисковый запрос, URL выдачи) для артикула.

    Поисковый запрос — сам артикул: он уникален, любые добавленные слова
    только сузили бы выдачу.
    """
    query = article.strip()

    params = {"q": query, "s": SORT_PRICE_ASC}
    if CONDITION_NEW_FILTER:
        params["f"] = CONDITION_NEW_FILTER
    if page > 1:
        params["p"] = str(page)

    url = f"{BASE_URL}/{REGION_SLUG}/{CATEGORY_SLUG}?{urlencode(params)}"
    return query, url


def condition_filter_applied() -> bool:
    """Был ли фактически применён URL-фильтр «только новое»."""
    return bool(CONDITION_NEW_FILTER)
