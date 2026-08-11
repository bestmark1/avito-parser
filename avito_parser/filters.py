"""Проверка объявлений на соответствие условиям задания и отбор топ-5.

Принцип: URL-фильтры Avito только сужают выдачу, а гарантию даёт этот модуль.
Правила подобраны так, чтобы не порождать ложных отсечений: потерять валидное
объявление хуже, чем пропустить сомнительное с пометкой.
"""

from .parser import Listing

LIMIT = 5

# Список подтверждающих названий. Это НЕ условие допуска, а подтверждение:
# нераспознанный город при региональном URL проходит с пометкой.
MOSCOW_REGION_CITIES = (
    "москва",
    "зеленоград",
    "химки",
    "балашиха",
    "мытищи",
    "подольск",
    "красногорск",
    "люберцы",
    "одинцово",
    "королёв",
    "королев",
    "щёлково",
    "щелково",
    "домодедово",
    "реутов",
    "жуковский",
    "пушкино",
    "раменское",
    "ногинск",
    "сергиев посад",
)

# Города, которые Avito регулярно подмешивает в московскую выдачу.
KNOWN_OTHER_REGIONS = (
    "санкт-петербург",
    "нижний новгород",
    "екатеринбург",
    "новосибирск",
    "казань",
    "самара",
    "ростов-на-дону",
    "краснодар",
    "воронеж",
    "уфа",
    "челябинск",
    "пермь",
    "волгоград",
    "тула",
    "калуга",
    "рязань",
    "тверь",
    "владимир",
    "ярославль",
)

USED_MARKERS = ("б/у", "б.у", "бу ", "бывш", "восстановлен", "под ремонт", "разбор")
NEW_MARKERS = ("новое", "новый", "новая")


def is_in_moscow_region(listing: Listing) -> bool:
    """Объявление относится к Москве или Московской области."""
    if listing.from_other_regions:
        return False

    location = listing.location.lower()
    if not location:
        return True

    if any(city in location for city in KNOWN_OTHER_REGIONS):
        return False

    if "московская область" in location:
        return True

    if any(city in location for city in MOSCOW_REGION_CITIES):
        return True

    # Регион задан в URL выдачи, а город не распознан — доверяем URL,
    # но оставляем след в отчёте.
    listing.notes.append("город не распознан, регион принят по фильтру выдачи")
    return True


def is_new_condition(listing: Listing, url_filter_applied: bool) -> bool:
    """Товар в состоянии «новое»."""
    haystack = f"{listing.condition} {listing.title}".lower()

    if any(marker in haystack for marker in USED_MARKERS):
        return False

    if any(marker in haystack for marker in NEW_MARKERS):
        listing.condition = "новое"
        return True

    if url_filter_applied:
        listing.condition = "новое (по фильтру поиска)"
        return True

    # Ни метки на карточке, ни применённого URL-фильтра — состояние ничем
    # не подтверждено, а задание требует гарантии.
    listing.notes.append("состояние не подтверждено")
    return False


def keep_valid(listings: list[Listing], url_filter_applied: bool) -> list[Listing]:
    """Оставить объявления, удовлетворяющие региону, состоянию и цене."""
    valid = []
    for listing in listings:
        if listing.price is None:
            continue
        if not is_in_moscow_region(listing):
            continue
        if not is_new_condition(listing, url_filter_applied):
            continue
        valid.append(listing)
    return valid


def select_cheapest(listings: list[Listing], limit: int = LIMIT) -> list[Listing]:
    """Отсортировать по возрастанию цены и взять первые limit штук."""
    ordered = sorted(listings, key=lambda item: item.price)
    return ordered[:limit]
