"""Unit: нормализация и транслитерация поисковых запросов."""

from app.search.aliases import expand_aliases
from app.search.normalize import normalize, query_variants, translit_en_to_ru, translit_ru_to_en


def test_normalize_basic():
    assert normalize("  МоСкВа!  ") == "москва"
    assert normalize("Орёл") == "орел"  # ё -> е
    assert normalize("Санкт-Петербург") == "санкт-петербург"
    assert normalize("жим, 2025 (Москва)") == "жим 2025 москва"


def test_translit_en_to_ru():
    assert "москва" in translit_en_to_ru("moskva")
    assert translit_en_to_ru("piter").startswith("пите")


def test_translit_ru_to_en():
    assert translit_ru_to_en("москва") == "moskva"
    assert translit_ru_to_en("тяга") == "tyaga"


def test_query_variants_latin_query_gets_russian_variant():
    variants = query_variants("moscow")
    assert variants[0] == "moscow"
    assert any("м" in v for v in variants[1:])


def test_alias_msk_expands_to_moscow():
    assert "москва" in expand_aliases("мск")


def test_alias_spb_expands_to_petersburg():
    assert "санкт-петербург" in expand_aliases("спб")
    assert "санкт-петербург" in expand_aliases("piter")


def test_alias_inside_long_query():
    expanded = expand_aliases(normalize("протокол жим мск"))
    assert any("москва" in e for e in expanded)
