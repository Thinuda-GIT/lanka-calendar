"""Validate the holiday data and build every output from it.

The YAML files in data/ are the only source of truth. This script:

1. validates them (dates, types, names, sources),
2. writes the bundled data for the Python and JavaScript packages,
3. builds the static site and API (JSON, CSV, iCalendar) into _site/.

Usage:
    python scripts/build.py                 # validate, write package data, build _site/
    python scripts/build.py --check         # validate and fail if package data is out of date
    python scripts/build.py --today 2026-12-17   # pretend "today" for next.json
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import re
import shutil
import sys
import unicodedata
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SITE_SRC = ROOT / "site"
SITE_OUT = ROOT / "_site"
PACKAGE_DATA = [
    ROOT / "python" / "src" / "lanka_calendar" / "data.json",
    ROOT / "js" / "data.json",
]
KINDS = ("public", "bank", "mercantile")
STATUSES = ("official", "provisional")
SITE_URL = "https://thinuda-git.github.io/lanka-calendar"


class DataError(Exception):
    """Raised when a data file breaks a rule. The message says which file and entry."""


def _as_date(value: Any, where: str) -> dt.date:
    if isinstance(value, dt.datetime):
        raise DataError(f"{where}: use a plain date (YYYY-MM-DD), not a date and time")
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return dt.date.fromisoformat(value)
        except ValueError as exc:
            raise DataError(f"{where}: {value} is not a real date") from exc
    raise DataError(f"{where}: expected a date like 2026-01-15, got {value!r}")


def _text(value: Any, where: str, *, required: bool) -> str:
    if value is None or value == "":
        if required:
            raise DataError(f"{where}: is required")
        return ""
    if not isinstance(value, str):
        raise DataError(f"{where}: must be text")
    if value != value.strip():
        raise DataError(f"{where}: has leading or trailing spaces")
    if unicodedata.normalize("NFC", value) != value:
        raise DataError(f"{where}: is not NFC-normalised Unicode")
    return value


def load_year(path: Path) -> dict[str, Any]:
    """Load and validate one data file. Returns a clean, JSON-ready dict."""
    name = path.name
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, ValueError) as exc:
        raise DataError(f"{name}: cannot be read ({exc}). Check for a date that is not a real date.") from exc
    if not isinstance(raw, dict):
        raise DataError(f"{name}: must be a mapping")
    year = raw.get("year")
    if not isinstance(year, int) or f"{year}.yaml" != name:
        raise DataError(f"{name}: 'year' must be an integer that matches the file name")
    status = raw.get("status")
    if status not in STATUSES:
        raise DataError(f"{name}: 'status' must be one of {', '.join(STATUSES)}")
    sources = raw.get("sources")
    if not isinstance(sources, list) or not sources:
        raise DataError(f"{name}: 'sources' must list at least one official source")
    clean_sources = []
    for i, src in enumerate(sources):
        where = f"{name} sources[{i}]"
        if not isinstance(src, dict):
            raise DataError(f"{where}: must have 'title' and 'url'")
        title = _text(src.get("title"), f"{where}.title", required=True)
        url = _text(src.get("url"), f"{where}.url", required=True)
        if not url.startswith("https://"):
            raise DataError(f"{where}.url: must start with https://")
        clean_sources.append({"title": title, "url": url})
    checked_on = _as_date(raw.get("checked_on"), f"{name} checked_on")

    entries = raw.get("holidays")
    if not isinstance(entries, list) or not entries:
        raise DataError(f"{name}: 'holidays' must be a non-empty list")
    holidays = []
    seen: set[tuple[str, str]] = set()
    previous: dt.date | None = None
    for i, entry in enumerate(entries):
        where = f"{name} holidays[{i}]"
        if not isinstance(entry, dict):
            raise DataError(f"{where}: must be a mapping")
        unknown = set(entry) - {"date", "name_en", "name_si", "name_ta", "types", "poya", "notes"}
        if unknown:
            raise DataError(f"{where}: unknown field(s) {', '.join(sorted(unknown))}")
        date = _as_date(entry.get("date"), f"{where}.date")
        if date.year != year:
            raise DataError(f"{where}: date {date} is not in {year}")
        if previous and date < previous:
            raise DataError(f"{where}: holidays must be sorted by date ({date} comes after {previous})")
        previous = date
        official = status == "official"
        name_en = _text(entry.get("name_en"), f"{where}.name_en", required=True)
        name_si = _text(entry.get("name_si"), f"{where}.name_si", required=official)
        name_ta = _text(entry.get("name_ta"), f"{where}.name_ta", required=official)
        types = entry.get("types")
        if (
            not isinstance(types, list)
            or not types
            or any(t not in KINDS for t in types)
            or len(set(types)) != len(types)
        ):
            raise DataError(f"{where}.types: must be a list using only {', '.join(KINDS)}")
        poya = entry.get("poya", False)
        if not isinstance(poya, bool):
            raise DataError(f"{where}.poya: must be true or false")
        key = (date.isoformat(), name_en)
        if key in seen:
            raise DataError(f"{where}: duplicate holiday {name_en} on {date}")
        seen.add(key)
        holidays.append(
            {
                "date": date.isoformat(),
                "name_en": name_en,
                "name_si": name_si,
                "name_ta": name_ta,
                "types": [k for k in KINDS if k in types],
                "poya": poya,
                "notes": _text(entry.get("notes"), f"{where}.notes", required=False),
            }
        )
    return {
        "year": year,
        "status": status,
        "sources": clean_sources,
        "checked_on": checked_on.isoformat(),
        "holidays": holidays,
    }


def load_all(data_dir: Path = DATA_DIR) -> list[dict[str, Any]]:
    """Load every data/<year>.yaml, sorted by year."""
    files = sorted(data_dir.glob("*.yaml"))
    if not files:
        raise DataError(f"no data files found in {data_dir}")
    return [load_year(f) for f in files]


# ---------------------------------------------------------------- outputs


def package_json(years: list[dict[str, Any]]) -> str:
    return json.dumps({"years": years}, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def to_csv(year: dict[str, Any]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\r\n")
    writer.writerow(
        ["date", "name_en", "name_si", "name_ta", "public", "bank", "mercantile", "poya", "notes"]
    )
    for h in year["holidays"]:
        writer.writerow(
            [
                h["date"],
                h["name_en"],
                h["name_si"],
                h["name_ta"],
                *("yes" if k in h["types"] else "no" for k in KINDS),
                "yes" if h["poya"] else "no",
                h["notes"],
            ]
        )
    return buf.getvalue()


def _ics_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _ics_fold(line: str) -> str:
    """Fold a content line at 75 octets (RFC 5545 section 3.1) without splitting UTF-8 characters."""
    out: list[str] = []
    current = ""
    limit = 75
    for ch in line:
        if len((current + ch).encode("utf-8")) > limit:
            out.append(current)
            current = " " + ch
            limit = 75
        else:
            current += ch
    out.append(current)
    return "\r\n".join(out)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def to_ics(years: list[dict[str, Any]], name: str) -> str:
    stamp = max(y["checked_on"] for y in years).replace("-", "") + "T000000Z"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//lanka-calendar//Sri Lanka holidays//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_ics_escape(name)}",
        "X-WR-TIMEZONE:Asia/Colombo",
        "REFRESH-INTERVAL;VALUE=DURATION:P7D",
        "X-PUBLISHED-TTL:P7D",
    ]
    for year in years:
        for h in year["holidays"]:
            day = dt.date.fromisoformat(h["date"])
            kinds = ", ".join(k.capitalize() for k in h["types"])
            desc = f"{kinds} holiday in Sri Lanka."
            if h["name_si"]:
                desc += f"\n{h['name_si']}"
            if h["name_ta"]:
                desc += f"\n{h['name_ta']}"
            if year["status"] != "official":
                desc += "\nProvisional: not yet confirmed by an official source."
            lines += [
                "BEGIN:VEVENT",
                f"UID:{h['date']}-{_slug(h['name_en'])}@lanka-calendar",
                f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{day.strftime('%Y%m%d')}",
                f"DTEND;VALUE=DATE:{(day + dt.timedelta(days=1)).strftime('%Y%m%d')}",
                f"SUMMARY:{_ics_escape(h['name_en'])}",
                f"DESCRIPTION:{_ics_escape(desc)}",
                f"CATEGORIES:{','.join(k.upper() for k in h['types'])}",
                "TRANSP:TRANSPARENT",
                "END:VEVENT",
            ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(_ics_fold(line) for line in lines) + "\r\n"


def next_holidays(years: list[dict[str, Any]], today: dt.date) -> dict[str, Any]:
    upcoming = [h for y in years for h in y["holidays"] if h["date"] >= today.isoformat()]
    result: dict[str, Any] = {"today": today.isoformat(), "next": upcoming[0] if upcoming else None}
    for kind in KINDS:
        match = next((h for h in upcoming if kind in h["types"]), None)
        result[f"next_{kind}"] = match
    return result


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")


def build_site(years: list[dict[str, Any]], today: dt.date, out: Path = SITE_OUT) -> None:
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SITE_SRC, out)
    api = out / "api" / "v1"
    summary = [
        {
            "year": y["year"],
            "status": y["status"],
            "checked_on": y["checked_on"],
            "count": len(y["holidays"]),
            "json": f"{SITE_URL}/api/v1/{y['year']}.json",
            "csv": f"{SITE_URL}/api/v1/{y['year']}.csv",
            "ics": f"{SITE_URL}/api/v1/{y['year']}.ics",
        }
        for y in years
    ]
    _write(api / "years.json", json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    for y in years:
        _write(api / f"{y['year']}.json", json.dumps(y, ensure_ascii=False, indent=2) + "\n")
        _write(api / f"{y['year']}.csv", "\ufeff" + to_csv(y))
        _write(api / f"{y['year']}.ics", to_ics([y], f"Sri Lanka holidays {y['year']}"))
        poya = [h for h in y["holidays"] if h["poya"]]
        _write(api / "poya" / f"{y['year']}.json", json.dumps(poya, ensure_ascii=False, indent=2) + "\n")
    _write(api / "all.ics", to_ics(years, "Sri Lanka holidays"))
    _write(api / "next.json", json.dumps(next_holidays(years, today), ensure_ascii=False, indent=2) + "\n")
    _write(out / "data.json", package_json(years))
    (out / ".nojekyll").write_text("", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--check", action="store_true", help="fail if the bundled package data is out of date"
    )
    parser.add_argument("--today", type=dt.date.fromisoformat, default=None, help="date to use for next.json")
    parser.add_argument("--no-site", action="store_true", help="skip building _site/")
    args = parser.parse_args(argv)
    try:
        years = load_all()
    except DataError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    expected = package_json(years)
    if args.check:
        stale = [p for p in PACKAGE_DATA if not p.exists() or p.read_text(encoding="utf-8") != expected]
        if stale:
            for p in stale:
                print(
                    f"error: {p.relative_to(ROOT)} is out of date. Run: python scripts/build.py",
                    file=sys.stderr,
                )
            return 1
        total = sum(len(y["holidays"]) for y in years)
        print(f"ok: {total} holidays in {len(years)} year(s), package data up to date")
        return 0
    for p in PACKAGE_DATA:
        _write(p, expected)
    if not args.no_site:
        build_site(years, args.today or dt.date.today())
    print(f"built: {sum(len(y['holidays']) for y in years)} holidays in {len(years)} year(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
