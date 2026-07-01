"""Unit: сопоставление файлов логотипов с регионами."""

from app.seed.logos import AUTO_THRESHOLD, fuzzy_match, match_logo


def test_curated_examples_from_spec():
    assert match_logo("logo_moskva")[0] == "RU-MOW"
    assert match_logo("logo_moskovskaya_obl")[0] == "RU-MOS"
    assert match_logo("logo_adigea")[0] == "RU-AD"
    assert match_logo("logo_buryatia")[0] == "RU-BU"
    assert match_logo("logo_Kamchatka")[0] == "RU-KAM"


def test_curated_has_full_confidence():
    code, confidence, method = match_logo("logo_moskva")
    assert confidence == 1.0
    assert method == "curated"


def test_fuzzy_match_close_name():
    code, score = fuzzy_match("logo_kamchatka")
    assert code == "RU-KAM"
    assert score >= AUTO_THRESHOLD


def test_fuzzy_unknown_name_low_confidence():
    _, score = fuzzy_match("logo_xyzqwabc123")
    assert score < AUTO_THRESHOLD
