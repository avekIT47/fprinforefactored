"""Integration: публичный API регионов."""

from tests.conftest import requires_db

pytestmark = requires_db


async def test_map_returns_89_regions(client):
    response = await client.get("/api/v1/regions/map")
    assert response.status_code == 200
    regions = response.json()
    assert len(regions) == 89
    with_path = [r for r in regions if r["map_path_id"]]
    assert len(with_path) == 89


async def test_map_contains_fixed_names(client):
    regions = {r["code"]: r for r in (await client.get("/api/v1/regions/map")).json()}
    assert regions["RU-VOR"]["name"] == "Воронежская область"
    assert regions["RU-STA"]["name"] == "Ставропольский край"
    assert regions["RU-YEV"]["name"] == "Еврейская автономная область"


async def test_region_detail_by_slug_and_code(client):
    by_slug = await client.get("/api/v1/regions/moskva")
    assert by_slug.status_code == 200
    assert by_slug.json()["code"] == "RU-MOW"

    by_code = await client.get("/api/v1/regions/RU-MOW")
    assert by_code.status_code == 200
    assert by_code.json()["slug"] == "moskva"


async def test_region_detail_includes_branch_and_neighbours(client):
    detail = (await client.get("/api/v1/regions/moskva")).json()
    assert detail["branch"] is not None
    assert detail["federal_district"] == "Центральный"
    assert len(detail["district_neighbours"]) == 17  # 18 регионов ЦФО минус сам регион


async def test_unknown_region_404(client):
    response = await client.get("/api/v1/regions/atlantida")
    assert response.status_code == 404


async def test_regions_list_filter_by_district(client):
    response = await client.get("/api/v1/regions", params={"district": "Уральский", "page_size": 100})
    items = response.json()["items"]
    assert len(items) == 6
    assert all(i["federal_district"] == "Уральский" for i in items)


async def test_sitemap_and_robots(client):
    sitemap = await client.get("/sitemap.xml")
    assert sitemap.status_code == 200
    assert "/regions/moskva" in sitemap.text
    robots = await client.get("/robots.txt")
    assert robots.status_code == 200
    assert "Disallow: /admin" in robots.text
    assert "Sitemap:" in robots.text
