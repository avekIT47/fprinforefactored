"""Поиск: full-text (tsvector, websearch) + fuzzy (pg_trgm) + алиасы.

Алгоритм:
  1. Нормализуем запрос (ё->е, lower, чистка) и строим варианты
     (транслитерация, алиасы: «мск» -> «москва»).
  2. Точный поиск: websearch_to_tsquery по индексу ts (russian config).
  3. Fuzzy: similarity() по title_norm и word_similarity() по search_text —
     ловит опечатки («камачатка», «владимировская»).
  4. Слияние результатов с весами, подсветка, подсказки.
"""

import html
import re
import uuid
from dataclasses import dataclass, field

from sqlalchemy import text as sa_text
from sqlalchemy.ext.asyncio import AsyncSession

from app.search.aliases import expand_aliases
from app.search.normalize import normalize, query_variants

_TYPE_WEIGHT = {
    "region": 1.0,
    "federation": 0.95,
    "person": 0.85,
    "protocol": 0.8,
    "competition": 0.8,
    "document": 0.75,
    "news": 0.7,
}


@dataclass
class SearchHit:
    entity_type: str
    entity_id: uuid.UUID
    title: str
    subtitle: str | None
    url: str
    score: float
    highlights: list[str] = field(default_factory=list)


def _highlight(title: str, words: list[str]) -> list[str]:
    """Безопасная подсветка: экранируем HTML, оборачиваем совпадения в <mark>."""
    escaped = html.escape(title)
    result = escaped
    for word in sorted(set(words), key=len, reverse=True):
        if len(word) < 2:
            continue
        pattern = re.compile(re.escape(html.escape(word)), re.IGNORECASE)
        result = pattern.sub(lambda m: f"<mark>{m.group(0)}</mark>", result)
    return [result] if "<mark>" in result else []


_FTS_SQL = sa_text(
    """
    SELECT entity_type, entity_id, title, subtitle, url,
           ts_rank(ts, websearch_to_tsquery('russian', :q)) AS rank
    FROM search_documents
    WHERE ts @@ websearch_to_tsquery('russian', :q)
      AND (:etype = 'all' OR entity_type = :etype)
    ORDER BY rank DESC
    LIMIT :lim
    """
)

_TRGM_SQL = sa_text(
    """
    SELECT entity_type, entity_id, title, subtitle, url,
           GREATEST(similarity(title_norm, :q), word_similarity(:q, search_text)) AS rank
    FROM search_documents
    WHERE (title_norm % :q OR :q <% search_text)
      AND (:etype = 'all' OR entity_type = :etype)
    ORDER BY rank DESC
    LIMIT :lim
    """
)

_SUGGEST_SQL = sa_text(
    """
    SELECT DISTINCT title, similarity(title_norm, :q) AS rank
    FROM search_documents
    WHERE entity_type IN ('region', 'federation') AND similarity(title_norm, :q) > 0.18
    ORDER BY rank DESC
    LIMIT 5
    """
)


async def search(
    db: AsyncSession,
    query: str,
    *,
    entity_type: str = "all",
    page: int = 1,
    page_size: int = 20,
) -> dict:
    base = normalize(query)
    variants = query_variants(query)
    for variant in list(variants):
        variants.extend(expand_aliases(variant))
    variants = list(dict.fromkeys(v for v in variants if v))[:6]

    merged: dict[tuple[str, uuid.UUID], SearchHit] = {}
    fetch_limit = max(60, page * page_size * 2)

    for i, variant in enumerate(variants):
        variant_weight = 1.0 if i == 0 else 0.92  # прямой запрос важнее раскрытого алиаса
        rows = await db.execute(_FTS_SQL, {"q": variant, "etype": entity_type, "lim": fetch_limit})
        for row in rows:
            key = (row.entity_type, row.entity_id)
            score = min(1.0, float(row.rank) * 2.2) * _TYPE_WEIGHT.get(row.entity_type, 0.7)
            score *= variant_weight
            if key not in merged or merged[key].score < score:
                merged[key] = SearchHit(
                    row.entity_type, row.entity_id, row.title, row.subtitle, row.url, score
                )
        rows = await db.execute(_TRGM_SQL, {"q": variant, "etype": entity_type, "lim": fetch_limit})
        for row in rows:
            key = (row.entity_type, row.entity_id)
            score = float(row.rank) * 0.9 * _TYPE_WEIGHT.get(row.entity_type, 0.7) * variant_weight
            if key not in merged or merged[key].score < score:
                merged[key] = SearchHit(
                    row.entity_type, row.entity_id, row.title, row.subtitle, row.url, score
                )

    hits = sorted(merged.values(), key=lambda h: h.score, reverse=True)
    total = len(hits)
    start = (page - 1) * page_size
    page_hits = hits[start : start + page_size]

    highlight_words = [w for v in variants for w in v.split()]
    for hit in page_hits:
        hit.highlights = _highlight(hit.title, highlight_words)

    suggestions: list[str] = []
    if base and (total == 0 or hits[0].score < 0.45 if hits else True):
        rows = await db.execute(_SUGGEST_SQL, {"q": base})
        suggestions = [row.title for row in rows]

    return {
        "query": query,
        "normalized_query": variants[1] if len(variants) > 1 and base != variants[1] else base,
        "total": total,
        "page": page,
        "page_size": page_size,
        "results": [
            {
                "type": h.entity_type,
                "title": h.title,
                "subtitle": h.subtitle,
                "url": h.url,
                "score": round(h.score, 4),
                "highlights": h.highlights,
            }
            for h in page_hits
        ],
        "suggestions": suggestions,
    }


async def suggest(db: AsyncSession, query: str) -> list[str]:
    base = normalize(query)
    if not base:
        return []
    variants = query_variants(query)
    for variant in list(variants):
        variants.extend(expand_aliases(variant))
    seen: dict[str, float] = {}
    for variant in dict.fromkeys(variants):
        rows = await db.execute(_SUGGEST_SQL, {"q": variant})
        for row in rows:
            seen[row.title] = max(seen.get(row.title, 0.0), float(row.rank))
    return [t for t, _ in sorted(seen.items(), key=lambda kv: kv[1], reverse=True)][:5]
