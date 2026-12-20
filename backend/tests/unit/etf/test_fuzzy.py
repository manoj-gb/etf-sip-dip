from app.domain.etf.fuzzy import fuzzy_contains, within_one_edit


def test_within_one_edit_accepts_typo_and_transposition() -> None:
    assert within_one_edit("niftybees", "niftybee")
    assert within_one_edit("niftybees", "niftybese")
    assert not within_one_edit("niftybees", "goldbees")


def test_fuzzy_contains_matches_symbol_typo() -> None:
    haystack = "NIFTYBEES Nippon India ETF Nifty BeES EQUITY Nifty 50"
    assert fuzzy_contains(haystack, "NIFTYBEE")
    assert fuzzy_contains(haystack, "NIFTYBEESS")
    assert not fuzzy_contains(haystack, "GOLD")
