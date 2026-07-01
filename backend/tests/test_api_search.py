"""Integration: поиск — примеры из ТЗ должны находить правильные регионы."""

import pytest

from tests.conftest import requires_db

pytestmark = requires_db


async def _top_titles(client, query: str) -> list[str]:
    response = await client.get("/api/v1/search", params={"q": query})
    assert response.status_code == 200, response.text
    return [r["title"] for r in response.json()["results"][:5]]


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("москва", "Москва"),
        ("мск", "Москва"),
        ("moscow", "Москва"),
        ("спб", "Санкт-Петербург"),
        ("piter", "Санкт-Петербург"),
        ("нижегородская край", "Нижегородская область"),
        ("еврейская автономская", "Еврейская автономная область"),
        ("владимировская", "Владимирская область"),
        ("камачатка", "Камчатский край"),
        ("адыгея", "Республика Адыгея"),
    ],
)
async def test_spec_queries_find_region(client, query, expected):
    titles = await _top_titles(client, query)
    assert any(expected in t for t in titles), f"{query!r}: {titles}"


async def test_search_returns_suggestions_for_typo(client):
    response = await client.get("/api/v1/search", params={"q": "масква"})
    body = response.json()
    found = [r["title"] for r in body["results"]] + body["suggestions"]
    assert any("Москва" in t for t in found)


async def test_search_highlights_are_safe_html(client):
    response = await client.get("/api/v1/search", params={"q": "москва"})
    for result in response.json()["results"]:
        for highlight in result["highlights"]:
            stripped = highlight.replace("<mark>", "").replace("</mark>", "")
            assert "<" not in stripped or "&lt;" in stripped


async def test_suggest_endpoint(client):
    response = await client.get("/api/v1/search/suggest", params={"q": "камачат"})
    assert response.status_code == 200
    assert any("Камчат" in s for s in response.json()["suggestions"])


async def test_search_type_filter(client):
    response = await client.get("/api/v1/search", params={"q": "москва", "type": "region"})
    assert all(r["type"] == "region" for r in response.json()["results"])


async def test_search_response_contract(client):
    body = (await client.get("/api/v1/search", params={"q": "мск"})).json()
    assert set(body) >= {"query", "normalized_query", "results", "suggestions", "total", "page"}
    if body["results"]:
        first = body["results"][0]
        assert set(first) >= {"type", "title", "url", "score", "highlights"}
        assert first["url"].startswith("/")
