"""Нормализация поисковых запросов: ё->е, нижний регистр, чистка символов,
транслитерация ru<->en для запросов вида «moscow» или «piter»."""

import re

_PUNCT_RE = re.compile(r"[^\w\s-]", re.UNICODE)
_SPACES_RE = re.compile(r"\s+")

# Транслитерация en -> ru (распространённые написания)
_EN_RU_MULTI = [
    ("shch", "щ"), ("sch", "щ"), ("yo", "ё"), ("zh", "ж"), ("kh", "х"), ("ts", "ц"),
    ("ch", "ч"), ("sh", "ш"), ("yu", "ю"), ("ya", "я"), ("ye", "е"), ("iy", "ий"),
]
_EN_RU_SINGLE = {
    "a": "а", "b": "б", "v": "в", "g": "г", "d": "д", "e": "е", "z": "з", "i": "и",
    "j": "й", "k": "к", "l": "л", "m": "м", "n": "н", "o": "о", "p": "п", "r": "р",
    "s": "с", "t": "т", "u": "у", "f": "ф", "h": "х", "c": "ц", "y": "ы", "w": "в",
    "x": "кс", "q": "к",
}

# Транслитерация ru -> en (ГОСТ-подобная, для индекса)
_RU_EN = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh",
    "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu",
    "я": "ya",
}

_HAS_CYRILLIC = re.compile(r"[а-яё]", re.IGNORECASE)
_HAS_LATIN = re.compile(r"[a-z]", re.IGNORECASE)


def normalize(text: str) -> str:
    """Базовая нормализация: lower, ё->е, удаление лишних символов."""
    text = text.lower().replace("ё", "е")
    text = _PUNCT_RE.sub(" ", text)
    return _SPACES_RE.sub(" ", text).strip()


def translit_en_to_ru(text: str) -> str:
    result = text.lower()
    for src, dst in _EN_RU_MULTI:
        result = result.replace(src, dst)
    return "".join(_EN_RU_SINGLE.get(ch, ch) for ch in result)


def translit_ru_to_en(text: str) -> str:
    return "".join(_RU_EN.get(ch, ch) for ch in text.lower())


def query_variants(query: str) -> list[str]:
    """Варианты запроса: нормализованный + транслитерации."""
    base = normalize(query)
    if not base:
        return []
    variants = [base]
    if _HAS_LATIN.search(base) and not _HAS_CYRILLIC.search(base):
        ru = normalize(translit_en_to_ru(base))
        if ru and ru != base:
            variants.append(ru)
    if _HAS_CYRILLIC.search(base):
        en = normalize(translit_ru_to_en(base))
        if en and en != base:
            variants.append(en)
    return variants
