"""Sri Lankan public, bank, mercantile and Poya holidays, from official sources.

The data is bundled with the package, so everything works offline.

>>> from lanka_calendar import is_holiday, next_holiday
>>> is_holiday("2026-12-25")
True
"""

from __future__ import annotations

import datetime as _dt
import json as _json
from dataclasses import dataclass
from functools import cache, lru_cache
from importlib import resources
from typing import Any, Literal, Union

__all__ = [
    "Holiday",
    "Kind",
    "UnsupportedYearError",
    "add_working_days",
    "holidays",
    "holidays_on",
    "is_holiday",
    "is_working_day",
    "next_holiday",
    "poya_days",
    "sources",
    "years",
]

__version__ = "0.1.0"

Kind = Literal["public", "bank", "mercantile"]
DateLike = Union[_dt.date, str]
_KINDS = ("public", "bank", "mercantile")


class UnsupportedYearError(ValueError):
    """Raised when asking about a year that has no data, instead of silently answering False."""


@dataclass(frozen=True)
class Holiday:
    """One holiday. A date can have more than one holiday (for example a Poya day and a festival)."""

    date: _dt.date
    name_en: str
    name_si: str
    name_ta: str
    types: tuple[str, ...]
    poya: bool
    notes: str = ""
    provisional: bool = False

    @property
    def is_public(self) -> bool:
        return "public" in self.types

    @property
    def is_bank(self) -> bool:
        return "bank" in self.types

    @property
    def is_mercantile(self) -> bool:
        return "mercantile" in self.types


@lru_cache(maxsize=1)
def _load() -> dict[int, dict[str, Any]]:
    raw = resources.files(__name__).joinpath("data.json").read_text(encoding="utf-8")
    return {int(y["year"]): y for y in _json.loads(raw)["years"]}


@cache
def _year_holidays(year: int) -> tuple[Holiday, ...]:
    data = _load().get(year)
    if data is None:
        supported = ", ".join(str(y) for y in sorted(_load()))
        raise UnsupportedYearError(f"No holiday data for {year}. Supported years: {supported}.")
    provisional = data["status"] != "official"
    entries: list[dict[str, Any]] = data["holidays"]
    return tuple(
        Holiday(
            date=_dt.date.fromisoformat(h["date"]),
            name_en=h["name_en"],
            name_si=h["name_si"],
            name_ta=h["name_ta"],
            types=tuple(h["types"]),
            poya=h["poya"],
            notes=h.get("notes", ""),
            provisional=provisional,
        )
        for h in entries
    )


def _to_date(value: DateLike) -> _dt.date:
    if isinstance(value, _dt.datetime):
        return value.date()
    if isinstance(value, _dt.date):
        return value
    if isinstance(value, str):
        try:
            return _dt.date.fromisoformat(value)
        except ValueError:
            raise ValueError(f"{value!r} is not a date. Use the form YYYY-MM-DD.") from None
    raise TypeError(f"expected a date or 'YYYY-MM-DD' string, got {type(value).__name__}")


def _check_kind(kind: str | None) -> None:
    if kind is not None and kind not in _KINDS:
        raise ValueError(f"kind must be one of {', '.join(_KINDS)} or None, got {kind!r}")


def years() -> list[int]:
    """Years that have data, oldest first."""
    return sorted(_load())


def sources(year: int) -> list[dict[str, str]]:
    """The official sources a year's data was taken from."""
    _year_holidays(year)
    return [dict(s) for s in _load()[year]["sources"]]


def holidays(year: int | None = None, kind: Kind | None = None) -> list[Holiday]:
    """All holidays, optionally for one year and/or one kind ("public", "bank", "mercantile")."""
    _check_kind(kind)
    chosen = [year] if year is not None else years()
    out = [h for y in chosen for h in _year_holidays(y)]
    return [h for h in out if kind is None or kind in h.types]


def holidays_on(date: DateLike) -> list[Holiday]:
    """Every holiday that falls on a date (usually zero or one)."""
    day = _to_date(date)
    return [h for h in _year_holidays(day.year) if h.date == day]


def is_holiday(date: DateLike, kind: Kind | None = None) -> bool:
    """True if the date is a holiday of the given kind (any kind when kind is None).

    Raises UnsupportedYearError for years without data, so a missing year is never mistaken
    for a normal working day.
    """
    _check_kind(kind)
    return any(kind is None or kind in h.types for h in holidays_on(date))


def poya_days(year: int) -> list[Holiday]:
    """Full moon Poya days of a year."""
    return [h for h in _year_holidays(year) if h.poya]


def next_holiday(from_date: DateLike | None = None, kind: Kind | None = None) -> Holiday | None:
    """The first holiday on or after from_date (default: today). None if the data runs out."""
    _check_kind(kind)
    start = _to_date(from_date) if from_date is not None else _dt.date.today()
    for year in years():
        if year < start.year:
            continue
        for h in _year_holidays(year):
            if h.date >= start and (kind is None or kind in h.types):
                return h
    return None


def is_working_day(date: DateLike, kind: Kind = "mercantile") -> bool:
    """True if the date is Monday to Friday and not a holiday of the given kind.

    Use kind="mercantile" for private-sector offices, "bank" for banks and "public" for
    government offices.
    """
    day = _to_date(date)
    return day.weekday() < 5 and not is_holiday(day, kind)


def add_working_days(date: DateLike, days: int, kind: Kind = "mercantile") -> _dt.date:
    """Move forward (or backward, for a negative number) by a number of working days."""
    day = _to_date(date)
    step = 1 if days >= 0 else -1
    remaining = abs(days)
    while remaining:
        day += _dt.timedelta(days=step)
        if is_working_day(day, kind):
            remaining -= 1
    return day
