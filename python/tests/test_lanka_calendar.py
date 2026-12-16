import datetime as dt

import pytest

import lanka_calendar as lc


def test_years_and_sources():
    assert lc.years() == [2026, 2027]
    assert lc.sources(2027)[0]["url"].startswith("https://www.cbsl.gov.lk/")
    with pytest.raises(lc.UnsupportedYearError):
        lc.sources(1999)


def test_known_holidays():
    assert lc.is_holiday("2026-12-25")
    assert lc.is_holiday(dt.date(2027, 2, 4), kind="mercantile")
    assert lc.is_holiday(dt.datetime(2027, 1, 15, 9, 30))
    assert not lc.is_holiday("2026-12-24")


def test_poya_days_are_public_and_bank_but_not_mercantile():
    poya = lc.poya_days(2026)
    assert len(poya) == 13  # 2026 has an extra (Adhi) month
    assert all(h.is_public and h.is_bank and not h.is_mercantile for h in poya)
    assert len(lc.poya_days(2027)) == 12


def test_two_holidays_on_one_day():
    names = {h.name_en for h in lc.holidays_on("2026-05-01")}
    assert names == {"Vesak Full Moon Poya Day", "May Day (International Workers' Day)"}


def test_vesak_2026_change():
    (may2,) = lc.holidays_on("2026-05-02")
    assert may2.types == ("bank", "mercantile")
    assert not lc.is_holiday("2026-05-02", kind="public")
    assert lc.is_holiday("2026-05-31", kind="public")
    assert "21 April 2026" in lc.holidays_on("2026-05-31")[0].notes


def test_filters():
    mercantile = lc.holidays(2027, kind="mercantile")
    assert all(h.is_mercantile for h in mercantile)
    assert len(mercantile) == 8
    assert len(lc.holidays()) == len(lc.holidays(2026)) + len(lc.holidays(2027))
    with pytest.raises(ValueError, match="kind"):
        lc.holidays(kind="weekend")  # type: ignore[arg-type]


def test_names_in_three_languages():
    h = lc.holidays_on("2026-04-14")[0]
    assert h.name_en == "Sinhala & Tamil New Year Day"
    assert h.name_si == "සිංහල හා දෙමළ අලුත් අවුරුදු දිනය"
    assert h.name_ta.startswith("சிங்கள")
    assert h.provisional is False


def test_unsupported_year_is_an_error_not_false():
    with pytest.raises(lc.UnsupportedYearError, match="Supported years: 2026, 2027"):
        lc.is_holiday("2030-01-01")


def test_bad_input():
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        lc.is_holiday("25/12/2026")
    with pytest.raises(TypeError):
        lc.is_holiday(20261225)  # type: ignore[arg-type]


def test_next_holiday():
    nxt = lc.next_holiday("2026-12-17")
    assert nxt is not None and nxt.date == dt.date(2026, 12, 23)
    merc = lc.next_holiday("2026-12-17", kind="mercantile")
    assert merc is not None and merc.name_en == "Christmas Day"
    assert lc.next_holiday("2026-12-26").date == dt.date(2027, 1, 15)  # type: ignore[union-attr]
    assert lc.next_holiday("2027-12-26") is None
    assert lc.next_holiday("2020-01-01").date == dt.date(2026, 1, 3)  # type: ignore[union-attr]
    assert lc.next_holiday() is None or lc.next_holiday().date >= dt.date.today()  # type: ignore[union-attr]


def test_working_days():
    assert lc.is_working_day("2026-12-24")
    assert not lc.is_working_day("2026-12-25")  # Christmas, Friday
    assert not lc.is_working_day("2026-12-26")  # Saturday
    # A Poya day is not a mercantile holiday, but it is a bank holiday.
    assert lc.is_working_day("2026-12-23")
    assert not lc.is_working_day("2026-12-23", kind="bank")
    assert lc.add_working_days("2026-12-24", 1) == dt.date(2026, 12, 28)
    assert lc.add_working_days("2026-12-28", -1) == dt.date(2026, 12, 24)
    assert lc.add_working_days("2026-12-24", 0) == dt.date(2026, 12, 24)
