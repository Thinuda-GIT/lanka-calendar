"""Tests for scripts/build.py: data validation and generated outputs."""

import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "scripts" / "build.py")
assert spec and spec.loader
build = importlib.util.module_from_spec(spec)
sys.modules["build"] = build
spec.loader.exec_module(build)

GOOD = """year: 2030
status: official
checked_on: 2030-01-01
sources:
  - title: "Official list"
    url: https://example.gov.lk/2030
holidays:
  - date: 2030-01-15
    name_en: "Tamil Thai Pongal Day"
    name_si: "දෙමළ තෛපොංගල් දිනය"
    name_ta: "தமிழ் தைப்பொங்கல் தினம்"
    types: [mercantile, public, bank]
    poya: false
"""


def write(tmp_path: Path, text: str, name: str = "2030.yaml") -> Path:
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_real_data_is_valid():
    years = build.load_all()
    assert [y["year"] for y in years] == [2026, 2027]
    for y in years:
        assert y["status"] == "official"
        assert all(s["url"].startswith("https://") for s in y["sources"])


def test_good_file_is_normalised(tmp_path):
    y = build.load_year(write(tmp_path, GOOD))
    assert y["holidays"][0]["types"] == ["public", "bank", "mercantile"]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (("year: 2030", "year: 2031"), "matches the file name"),
        (("status: official", "status: maybe"), "status"),
        (("https://example.gov.lk/2030", "http://example.gov.lk"), "https://"),
        (("date: 2030-01-15", "date: 2031-01-15"), "is not in 2030"),
        (("date: 2030-01-15", "date: 2030-02-30"), "not a real date"),
        (("types: [mercantile, public, bank]", "types: [weekend]"), "types"),
        (("types: [mercantile, public, bank]", "types: [bank, bank]"), "types"),
        (("    poya: false", "    poya: maybe"), "poya"),
        (('name_si: "දෙමළ තෛපොංගල් දිනය"', 'name_si: ""'), "name_si: is required"),
        (('name_en: "Tamil Thai Pongal Day"', 'name_en: " Pongal"'), "spaces"),
        (("    poya: false", "    poya: false\n    colour: red"), "unknown field"),
        (("checked_on: 2030-01-01", "checked_on: soon"), "checked_on"),
    ],
)
def test_rules(tmp_path, change, message):
    with pytest.raises(build.DataError, match=message):
        build.load_year(write(tmp_path, GOOD.replace(*change)))


def test_provisional_years_may_skip_translations(tmp_path):
    text = GOOD.replace("status: official", "status: provisional").replace(
        'name_si: "දෙමළ තෛපොංගල් දිනය"', 'name_si: ""'
    )
    assert build.load_year(write(tmp_path, text))["status"] == "provisional"


def test_rejects_non_nfc_text(tmp_path):
    decomposed = "e\u0301"
    with pytest.raises(build.DataError, match="NFC"):
        build.load_year(write(tmp_path, GOOD.replace("Tamil Thai Pongal Day", f"Pongal {decomposed}")))


def test_rejects_duplicates_and_unsorted(tmp_path):
    entry = GOOD.split("holidays:\n")[1]
    with pytest.raises(build.DataError, match="duplicate"):
        build.load_year(write(tmp_path, GOOD + entry))
    earlier = entry.replace("2030-01-15", "2030-01-01")
    with pytest.raises(build.DataError, match="sorted"):
        build.load_year(write(tmp_path, GOOD + earlier))


def test_ics_lines_are_folded_and_valid():
    ics = build.to_ics(build.load_all(), "Sri Lanka holidays")
    assert ics.startswith("BEGIN:VCALENDAR\r\n") and ics.endswith("END:VCALENDAR\r\n")
    for line in ics.split("\r\n"):
        assert len(line.encode("utf-8")) <= 75
    assert ics.count("BEGIN:VEVENT") == ics.count("END:VEVENT") == 52
    uids = [line for line in ics.split("\r\n") if line.startswith("UID:")]
    assert len(uids) == len(set(uids))


def test_ics_parses_with_icalendar():
    icalendar = pytest.importorskip("icalendar")
    cal = icalendar.Calendar.from_ical(build.to_ics(build.load_all(), "x"))
    events = [c for c in cal.walk("VEVENT")]
    assert events[0]["SUMMARY"] == "Duruthu Full Moon Poya Day"
    assert "දුරුතු" in str(events[0]["DESCRIPTION"])


def test_csv_has_one_row_per_holiday():
    y = build.load_all()[0]
    rows = build.to_csv(y).strip().split("\r\n")
    assert rows[0].startswith("date,name_en")
    assert len(rows) == len(y["holidays"]) + 1


def test_next_holidays():
    nxt = build.next_holidays(build.load_all(), dt.date(2026, 12, 17))
    assert nxt["next"]["date"] == "2026-12-23"
    assert nxt["next_mercantile"]["date"] == "2026-12-25"
    assert build.next_holidays(build.load_all(), dt.date(2028, 1, 1))["next"] is None


def test_package_data_is_up_to_date():
    expected = build.package_json(build.load_all())
    for p in build.PACKAGE_DATA:
        assert p.read_text(encoding="utf-8") == expected, f"{p} is stale: run python scripts/build.py"


def test_build_site(tmp_path):
    out = tmp_path / "site"
    build.build_site(build.load_all(), dt.date(2026, 12, 17), out)
    years = json.loads((out / "api" / "v1" / "years.json").read_text(encoding="utf-8"))
    assert [y["year"] for y in years] == [2026, 2027]
    assert (out / "api" / "v1" / "2027.ics").exists()
    assert (out / "index.html").exists()
