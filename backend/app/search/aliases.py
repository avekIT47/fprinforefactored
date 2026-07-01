"""Алиасы поиска: сокращения и народные названия -> канонические термины.

Базовый словарь собирается из справочника регионов (regions_data),
сюда добавляются только общесайтовые сокращения.
"""

from app.search.normalize import normalize
from app.seed.regions_data import REGIONS

_EXTRA_ALIASES: dict[str, list[str]] = {
    "фпр": ["федерация пауэрлифтинга россии"],
    "чр": ["чемпионат россии"],
    "пр": ["первенство россии"],
}


def _build() -> dict[str, list[str]]:
    table: dict[str, list[str]] = {}
    for region in REGIONS:
        canonical = normalize(region["name"])
        for alias in region["aliases"]:
            table.setdefault(normalize(alias), []).append(canonical)
    for alias, targets in _EXTRA_ALIASES.items():
        table.setdefault(normalize(alias), []).extend(targets)
    return table


ALIASES: dict[str, list[str]] = _build()


def expand_aliases(normalized_query: str) -> list[str]:
    """Возвращает дополнительные варианты запроса с раскрытыми алиасами."""
    expansions: list[str] = []
    if normalized_query in ALIASES:
        expansions.extend(ALIASES[normalized_query])
    words = normalized_query.split()
    if len(words) > 1:
        replaced = [" ".join(ALIASES[w][0] if w in ALIASES else w for w in words)]
        expansions.extend(r for r in replaced if r != normalized_query)
    return list(dict.fromkeys(expansions))
