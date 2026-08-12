"""Получение HTML страницы выдачи: живой запрос либо сохранённый файл.

Блокировка — это результат работы, а не исключение: любая неудача
возвращается объектом FetchResult с ok=False и человекочитаемой причиной.

Здесь намеренно нет cookies, авторизации, прокси и обхода проверок —
задание этого не требует и прямо исключает.
"""

import time
from dataclasses import dataclass
from pathlib import Path

import requests

REQUEST_TIMEOUT = 15

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# Маркеры страницы проверки: Avito отдаёт её с кодом 200, поэтому
# по одному лишь HTTP-статусу блокировку не распознать.
BLOCK_MARKERS = (
    "Доступ ограничен",
    "проблема с IP",
    "firewall",
    "Подтвердите, что вы не робот",
    "captcha",
)

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


@dataclass
class FetchResult:
    """Результат попытки получить страницу."""

    html: str | None
    ok: bool
    error: str | None = None


def fetch_live(url: str, timeout: int = REQUEST_TIMEOUT) -> FetchResult:
    """Запросить страницу выдачи по сети. Один повтор при сетевой ошибке."""
    last_error = None

    for attempt in range(2):
        try:
            response = requests.get(url, headers=HEADERS, timeout=timeout)
        except requests.Timeout:
            last_error = "страница недоступна: истекло время ожидания"
        except requests.RequestException as exc:
            last_error = f"страница недоступна: {type(exc).__name__}"
        else:
            if response.status_code in (403, 429):
                return FetchResult(
                    None, False, f"доступ ограничен (HTTP {response.status_code})"
                )
            if response.status_code != 200:
                return FetchResult(
                    None, False, f"неожиданный ответ (HTTP {response.status_code})"
                )
            if _looks_blocked(response.text):
                return FetchResult(None, False, "страница проверки Avito")
            return FetchResult(response.text, True)

        if attempt == 0:
            time.sleep(2)

    return FetchResult(None, False, last_error)


def fetch_fixture(article: str, page: int = 1, fixtures_dir=None) -> FetchResult:
    """Прочитать сохранённую страницу выдачи из каталога с HTML.

    Имена файлов не навязываются: сначала проверяются ожидаемые имена
    (``21830S1400.html``, ``21830S1400_p2.html``), а если их нет — берутся
    любые файлы каталога, в имени которых встречается артикул. Это позволяет
    без переименования читать страницы, сохранённые кем-то другим, например
    ``Кронштейн КПП 21830S1400 — Авито.html``.
    """
    directory = Path(fixtures_dir) if fixtures_dir else FIXTURES_DIR

    if not directory.exists():
        return FetchResult(None, False, f"каталог {directory} не найден")

    path = _find_saved_page(directory, article, page)

    if path is None:
        if page > 1:
            # Второй страницы может просто не быть — это не ошибка.
            return FetchResult(None, False, "сохранённой второй страницы нет")
        return FetchResult(None, False, "нет сохранённой страницы для артикула")

    return FetchResult(path.read_text(encoding="utf-8", errors="replace"), True)


def _find_saved_page(directory: Path, article: str, page: int) -> Path | None:
    """Найти файл страницы: сначала по ожидаемому имени, затем по вхождению артикула."""
    expected = f"{article}.html" if page == 1 else f"{article}_p{page}.html"
    if (directory / expected).exists():
        return directory / expected

    needle = article.lower()
    matches = sorted(
        path
        for path in directory.iterdir()
        if path.is_file()
        and path.suffix.lower() in (".html", ".htm")
        and needle in path.name.lower()
    )

    # Файлы одного артикула читаются по порядку имён: первый — страница 1.
    return matches[page - 1] if len(matches) >= page else None


def _looks_blocked(html: str) -> bool:
    lowered = html.lower()
    return any(marker.lower() in lowered for marker in BLOCK_MARKERS)
