"""Unit: парсеры страниц fpr-info.ru на HTML-фикстурах со старой разметкой."""

from app.parsers.fpr_info import (
    discover_archive_links,
    match_region_code,
    parse_calendar,
    parse_federations,
    parse_protocols,
    parse_sites,
)

FEDERAC_HTML = """
<html><body><table>
<tr><td>Московская область</td><td>Иванов Пётр Сидорович</td>
    <td>mo-fpr@mail.ru, +7 (495) 123-45-67</td></tr>
<tr><td>Республика Адыгея</td><td>Петров И.С.</td><td>adygeya@fpr.ru</td></tr>
<tr><td>Какой-то мусор без региона</td><td>контакты</td></tr>
</table></body></html>
"""

SAITY_HTML = """
<html><body>
<p>Москва — <a href="http://power-moscow.ru">официальный сайт</a>,
   <a href="https://vk.com/fpr_moscow">группа ВК</a></p>
<p>Камчатский край — <a href="http://kamchatka-power.ru">сайт федерации</a></p>
<p><a href="http://fpr-info.ru/main.htm">внутренняя ссылка</a></p>
</body></html>
"""

KALENDAR_HTML = """
<html><body>
<p>Календарь 2025</p>
<table>
<tr><td>15.02 - 18.02</td><td>Чемпионат России по жиму, г. Самара, Самарская область</td></tr>
<tr><td>10.03.2025</td><td>Кубок Москвы по троеборью классическому</td></tr>
</table>
</body></html>
"""

PROTOKOL_HTML = """
<html><body>
<a href="prot/chr2025_zhim.pdf">Протокол Чемпионата России по жиму 2025</a>
<a href="prot/pervenstvo_2024.xls">Результаты первенства 2024, Москва</a>
<a href="arhiv2023.htm">Архив протоколов 2023</a>
<a href="kontakty.htm">Контакты</a>
</body></html>
"""


def test_match_region_code_exact_and_substring():
    assert match_region_code("Московская область") == "RU-MOS"
    assert match_region_code("г. Самара, Самарская область") == "RU-SAM"
    assert match_region_code("совершенно другой текст") is None


def test_match_region_handles_legacy_typo():
    # алиасы включают легаси-написания
    assert match_region_code("Нижегородская край") == "RU-NIZ"
    assert match_region_code("Еврейская автономская область") == "RU-YEV"


def test_parse_federations_extracts_contacts_and_person():
    entities = parse_federations(FEDERAC_HTML, "http://fpr-info.ru/federac.htm")
    by_region = {e.payload["region_code"]: e for e in entities}
    assert "RU-MOS" in by_region
    mos = by_region["RU-MOS"].payload
    assert "mo-fpr@mail.ru" in mos["emails"]
    assert any("495" in p for p in mos["phones"])
    assert "RU-AD" in by_region
    assert by_region["RU-AD"].payload["emails"] == ["adygeya@fpr.ru"]
    # сырой фрагмент сохраняется
    assert by_region["RU-MOS"].raw_fragment


def test_parse_sites_binds_links_to_regions():
    entities = parse_sites(SAITY_HTML, "http://fpr-info.ru/saity.htm")
    payloads = [e.payload for e in entities]
    moscow_site = [p for p in payloads if p["region_code"] == "RU-MOW" and p["kind"] == "website"]
    assert moscow_site and moscow_site[0]["url"] == "http://power-moscow.ru"
    vk = [p for p in payloads if p["kind"] == "vk"]
    assert vk and vk[0]["region_code"] == "RU-MOW"
    kam = [p for p in payloads if p["region_code"] == "RU-KAM"]
    assert kam
    # внутренние ссылки источника отфильтрованы
    assert not any("fpr-info" in p["url"] for p in payloads)


def test_parse_calendar_extracts_events_with_year_context():
    entities = parse_calendar(KALENDAR_HTML, "http://fpr-info.ru/kalendar.htm")
    assert entities
    first = entities[0].payload
    assert first["starts_on"] == "2025-02-15"
    assert first["region_code"] == "RU-SAM"
    second = entities[1].payload
    assert second["starts_on"] == "2025-03-10"
    assert second["region_code"] == "RU-MOW"


def test_parse_protocols_extracts_files_and_years():
    entities = parse_protocols(PROTOKOL_HTML, "http://fpr-info.ru/protokol.htm")
    payloads = [e.payload for e in entities]
    pdf = [p for p in payloads if p["url"].endswith(".pdf")]
    assert pdf and pdf[0]["year"] == 2025 and pdf[0]["discipline"] == "Жим"
    xls = [p for p in payloads if p["url"].endswith(".xls")]
    assert xls and xls[0]["year"] == 2024 and xls[0]["region_code"] == "RU-MOW"


def test_discover_archive_links_finds_archives_only():
    links = discover_archive_links(PROTOKOL_HTML, "http://fpr-info.ru/protokol.htm")
    assert "http://fpr-info.ru/arhiv2023.htm" in links
    assert not any("kontakty" in link for link in links)
