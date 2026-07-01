"""Unit: справочник регионов — полнота и исправление ошибок легаси-карты."""

from app.seed.regions_data import LOGO_FILE_MAP, REGIONS

BY_CODE = {r["code"]: r for r in REGIONS}


def test_total_count_is_89():
    assert len(REGIONS) == 89


def test_all_89_regions_have_map_paths():
    # 85 из легаси-карты + 4 новых субъекта (ДНР/ЛНР/Запорожская/Херсонская)
    assert sum(1 for r in REGIONS if r["map"]) == 89


def test_legacy_error_vor_is_voronezh_not_stavropol():
    assert BY_CODE["RU-VOR"]["name"] == "Воронежская область"
    assert BY_CODE["RU-STA"]["name"] == "Ставропольский край"


def test_legacy_typos_fixed():
    assert BY_CODE["RU-YEV"]["name"] == "Еврейская автономная область"
    assert BY_CODE["RU-NIZ"]["name"] == "Нижегородская область"
    assert BY_CODE["RU-VLA"]["name"] == "Владимирская область"
    assert BY_CODE["RU-KAM"]["name"] == "Камчатский край"
    assert BY_CODE["RU-NEN"]["name"] == "Ненецкий автономный округ"
    assert BY_CODE["RU-PER"]["name"] == "Пермский край"


def test_federal_districts_are_canonical():
    districts = {r["district"] for r in REGIONS}
    assert districts == {
        "Центральный", "Северо-Западный", "Южный", "Северо-Кавказский",
        "Приволжский", "Уральский", "Сибирский", "Дальневосточный",
    }


def test_slugs_are_url_safe():
    for region in REGIONS:
        slug = region["slug"]
        assert slug == slug.lower()
        assert " " not in slug
        assert all(ch.isascii() for ch in slug)


def test_logo_map_targets_exist():
    for filename, code in LOGO_FILE_MAP.items():
        assert code in BY_CODE, f"{filename} -> {code}: код не найден"
