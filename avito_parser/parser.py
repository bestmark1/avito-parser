"""Разбор страницы выдачи Avito: карточки объявлений, цена, дедупликация.

Селекторы опираются на атрибуты data-marker, а не на CSS-классы:
классы у Avito генерируются сборщиком и меняются от релиза к релизу.
"""

import re
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

BASE_URL = "https://www.avito.ru"

# Атрибуты разметки выдачи.
MARKER_ITEM = "item"
MARKER_TITLE = "item-title"
MARKER_PRICE = "item-price"
MARKER_ADDRESS = "item-address"
MARKER_PARAMS = "item-specific-params"

# Заголовок блока с объявлениями из соседних регионов.
OTHER_REGIONS_TEXTS = ("другие регионы", "объявлени", "из других регионов")


@dataclass
class Listing:
    """Одно объявление из выдачи."""

    item_id: str
    title: str = ""
    price: int | None = None
    location: str = ""
    condition: str = ""
    url: str = ""
    from_other_regions: bool = False
    notes: list[str] = field(default_factory=list)


def parse_listings(html: str) -> list[Listing]:
    """Разобрать HTML выдачи в список объявлений без дублей."""
    if not html:
        return []

    soup = BeautifulSoup(html, "html.parser")
    listings: list[Listing] = []
    seen_keys: set[str] = set()
    in_other_regions = False

    for node in soup.find_all(True):
        if _is_other_regions_heading(node):
            in_other_regions = True
            continue

        if node.get("data-marker") != MARKER_ITEM:
            continue

        listing = _parse_one_card(node)
        if listing is None:
            continue

        listing.from_other_regions = in_other_regions

        key = listing.item_id or urlparse(listing.url).path
        if not key or key in seen_keys:
            continue
        seen_keys.add(key)

        listings.append(listing)

    return listings


def parse_price(text: str | None) -> int | None:
    """Превратить «1 234 567 ₽» в 1234567. «Договорная» и пустое → None."""
    if not text:
        return None

    digits = re.sub(r"[^\d]", "", text)
    if not digits:
        return None

    value = int(digits)
    return value if value > 0 else None


def _parse_one_card(node) -> Listing | None:
    """Разобрать одну карточку. Сбой на карточке не роняет всю страницу."""
    try:
        item_id = str(node.get("data-item-id") or node.get("id") or "").strip()

        title_node = node.find(attrs={"data-marker": MARKER_TITLE})
        title = title_node.get_text(strip=True) if title_node else ""

        href = title_node.get("href") if title_node else ""
        url = urljoin(BASE_URL, href.split("?")[0]) if href else ""

        price = _extract_price(node)
        location = _extract_text(node, MARKER_ADDRESS)
        condition = _extract_text(node, MARKER_PARAMS)

        if not title and not url:
            return None

        return Listing(
            item_id=item_id,
            title=title,
            price=price,
            location=location,
            condition=condition,
            url=url,
        )
    except (AttributeError, ValueError, TypeError):
        return None


def _extract_price(node) -> int | None:
    """Цену берём из мета-тега (там она уже числом), иначе из текста."""
    meta = node.find("meta", attrs={"itemprop": "price"})
    if meta and meta.get("content"):
        price = parse_price(meta["content"])
        if price is not None:
            return price

    price_node = node.find(attrs={"data-marker": MARKER_PRICE})
    return parse_price(price_node.get_text(strip=True)) if price_node else None


def _extract_text(node, marker: str) -> str:
    found = node.find(attrs={"data-marker": marker})
    return found.get_text(" ", strip=True) if found else ""


def _is_other_regions_heading(node) -> bool:
    """Найти разделитель, после которого идут объявления из других регионов."""
    marker = node.get("data-marker") or ""
    if "other-regions" in marker:
        return True

    if node.name not in ("h1", "h2", "h3", "div", "span"):
        return False

    # Заголовок короткий — иначе под условие попал бы весь контейнер страницы.
    text = node.get_text(" ", strip=True).lower()
    if len(text) > 60:
        return False

    return "других регион" in text
