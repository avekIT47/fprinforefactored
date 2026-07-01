"""Парсеры страниц fpr-info.ru (selectolax — быстрый и терпимый к старой разметке).

Страницы:
  /federac.htm — региональные федерации: регион, руководитель, контакты
  /saity.htm   — сайты региональных отделений
  /kalendar.htm — календарь соревнований
  /protokol.htm — ссылки на протоколы (+ архивы, найденные при обходе)

Извлечённые сущности — словарики ParsedEntity, дальше их сопоставляет importer.
Нераспознанные фрагменты сохраняются в raw_fragment, ничего не выбрасываем.
"""

import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urljoin

from selectolax.parser import HTMLParser

from app.search.normalize import normalize
from app.seed.regions_data import REGIONS

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+7|8)[\s(-]*\d{3}[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}")
YEAR_RE = re.compile(r"(19|20)\d{2}")
DATE_RANGE_RE = re.compile(r"(\d{1,2})[.\-/](\d{1,2})(?:[.\-/](\d{2,4}))?")
PROTOCOL_EXT_RE = re.compile(r"\.(pdf|xlsx?|docx?|zip|rar)$", re.IGNORECASE)

# Индекс «нормализованное имя/алиас -> код региона» для сопоставления строк
_REGION_LOOKUP: dict[str, str] = {}
for _r in REGIONS:
    _REGION_LOOKUP[normalize(_r["name"])] = _r["code"]
    for _a in _r["aliases"]:
        _REGION_LOOKUP.setdefault(normalize(_a), _r["code"])


@dataclass
class ParsedEntity:
    entity_type: str  # branch_info / branch_link / competition / protocol_link / document_link
    payload: dict[str, Any] = field(default_factory=dict)
    raw_fragment: str = ""


_LOOKUP_KEYS_BY_LEN = sorted(_REGION_LOOKUP, key=len, reverse=True)


def match_region_code(text: str) -> str | None:
    """Ищет регион в свободном тексте по названию или алиасу.

    Учитывает падежи русского языка: после точного и подстрочного совпадения
    пробуем стем (ключ без последней буквы): «Кубок Москвы» -> «москв» -> Москва.
    """
    norm = normalize(text)
    if not norm:
        return None
    if norm in _REGION_LOOKUP:
        return _REGION_LOOKUP[norm]
    # совпадение по подстроке: длинные ключи проверяем первыми
    for key in _LOOKUP_KEYS_BY_LEN:
        if len(key) >= 5 and key in norm:
            return _REGION_LOOKUP[key]
    # стем-совпадение для косвенных падежей
    for key in _LOOKUP_KEYS_BY_LEN:
        if len(key) >= 6 and key[:-1] in norm:
            return _REGION_LOOKUP[key]
    return None


_ROW_TAGS = {"tr", "p", "li", "div"}


def _text_rows(html: str) -> list[str]:
    """Возвращает текстовые строки из таблиц/абзацев старой разметки
    строго в порядке документа (важно для контекста года в календаре)."""
    tree = HTMLParser(html)
    rows: list[str] = []
    root = tree.body or tree.root
    if root is None:
        return rows
    for node in root.traverse(include_text=False):
        if node.tag in _ROW_TAGS:
            text = node.text(separator=" ", strip=True)
            if text and len(text) > 3:
                rows.append(re.sub(r"\s+", " ", text))
    # убираем дубликаты, сохраняя порядок (div может дублировать tr)
    return list(dict.fromkeys(rows))


def parse_federations(html: str, page_url: str) -> list[ParsedEntity]:
    """/federac.htm: строки вида «Регион — Федерация — руководитель — контакты»."""
    entities: list[ParsedEntity] = []
    for row in _text_rows(html):
        code = match_region_code(row)
        if not code:
            continue
        emails = EMAIL_RE.findall(row)
        phones = [re.sub(r"\s+", " ", p).strip() for p in PHONE_RE.findall(row)]
        # Кандидат в руководители: «Фамилия И.О.» или «Фамилия Имя Отчество»
        person = None
        person_match = re.search(
            r"([А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+)?|[А-ЯЁ][а-яё]+\s+[А-ЯЁ]\.\s*[А-ЯЁ]\.)",
            row,
        )
        if person_match:
            candidate = person_match.group(1)
            # отбрасываем ложные срабатывания на названия регионов
            if not match_region_code(candidate):
                person = candidate.strip()
        if not (emails or phones or person):
            continue
        entities.append(
            ParsedEntity(
                entity_type="branch_info",
                payload={
                    "region_code": code,
                    "person": person,
                    "emails": emails,
                    "phones": phones,
                },
                raw_fragment=row[:2000],
            )
        )
    return entities


def parse_sites(html: str, page_url: str) -> list[ParsedEntity]:
    """/saity.htm: ссылки на сайты/соцсети региональных отделений."""
    entities: list[ParsedEntity] = []
    tree = HTMLParser(html)
    for link_node in tree.css("a[href]"):
        href = (link_node.attributes.get("href") or "").strip()
        if not href or href.startswith(("mailto:", "#", "javascript:")):
            continue
        url = urljoin(page_url, href)
        if not url.startswith("http"):
            continue
        # контекст: текст ссылки + текст родительской строки
        context = link_node.text(strip=True) or ""
        parent = link_node.parent
        for _ in range(3):
            if parent is None:
                break
            parent_text = parent.text(separator=" ", strip=True)
            if parent_text and len(parent_text) > len(context):
                context = parent_text
                break
            parent = parent.parent
        code = match_region_code(context)
        if not code:
            continue
        kind = "website"
        low = url.lower()
        if "vk.com" in low:
            kind = "vk"
        elif "t.me" in low or "telegram" in low:
            kind = "telegram"
        elif "youtube" in low or "youtu.be" in low:
            kind = "youtube"
        if "fpr-info" in low:
            continue  # внутренние ссылки источника
        entities.append(
            ParsedEntity(
                entity_type="branch_link",
                payload={"region_code": code, "url": url, "kind": kind},
                raw_fragment=context[:2000],
            )
        )
    return entities


def parse_calendar(html: str, page_url: str) -> list[ParsedEntity]:
    """/kalendar.htm: строки «дата — название — город»."""
    entities: list[ParsedEntity] = []
    current_year: int | None = None
    for row in _text_rows(html):
        year_match = YEAR_RE.search(row)
        if year_match and len(row) < 60:
            current_year = int(year_match.group(0))
        dates = DATE_RANGE_RE.findall(row)
        if not dates or len(row) < 25:
            continue
        title = row
        code = match_region_code(row)
        day, month, year = dates[0]
        year_value = year or (str(current_year) if current_year else None)
        if not year_value:
            continue
        if len(year_value) == 2:
            year_value = f"20{year_value}"
        try:
            starts_on = f"{int(year_value):04d}-{int(month):02d}-{int(day):02d}"
        except ValueError:
            continue
        entities.append(
            ParsedEntity(
                entity_type="competition",
                payload={
                    "title": title[:400],
                    "starts_on": starts_on,
                    "region_code": code,
                    "source_url": page_url,
                },
                raw_fragment=row[:2000],
            )
        )
    return entities


def parse_protocols(html: str, page_url: str) -> list[ParsedEntity]:
    """/protokol.htm и архивы: ссылки на файлы протоколов."""
    entities: list[ParsedEntity] = []
    tree = HTMLParser(html)
    for link_node in tree.css("a[href]"):
        href = (link_node.attributes.get("href") or "").strip()
        if not href:
            continue
        url = urljoin(page_url, href)
        text = link_node.text(strip=True) or href.rsplit("/", 1)[-1]
        is_file = bool(PROTOCOL_EXT_RE.search(url))
        looks_like_protocol = "проток" in text.lower() or "результат" in text.lower()
        if not (is_file or looks_like_protocol):
            continue
        year_match = YEAR_RE.search(text) or YEAR_RE.search(url)
        year = int(year_match.group(0)) if year_match else None
        discipline = None
        low_text = text.lower()
        if "жим" in low_text:
            discipline = "Жим"
        elif "тяга" in low_text or "тяге" in low_text:
            discipline = "Становая тяга"
        elif "троебор" in low_text:
            discipline = "Троеборье"
        entities.append(
            ParsedEntity(
                entity_type="protocol_link",
                payload={
                    "title": text[:400],
                    "url": url,
                    "year": year,
                    "discipline": discipline,
                    "region_code": match_region_code(text),
                },
                raw_fragment=text[:2000],
            )
        )
    return entities


def discover_archive_links(html: str, page_url: str) -> list[str]:
    """Находит ссылки на страницы архивов протоколов/документов для обхода."""
    tree = HTMLParser(html)
    found: list[str] = []
    for link_node in tree.css("a[href]"):
        href = (link_node.attributes.get("href") or "").strip()
        text = (link_node.text(strip=True) or "").lower()
        if not href or not href.lower().endswith((".htm", ".html")):
            continue
        if any(word in text for word in ("архив", "проток", "документ", "положени")) or any(
            word in href.lower() for word in ("protokol", "arhiv", "archive", "dokum")
        ):
            url = urljoin(page_url, href)
            if url.startswith("http") and "fpr-info" in url:
                found.append(url)
    return list(dict.fromkeys(found))
