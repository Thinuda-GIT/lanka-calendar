# lanka-calendar

**Sri Lankan public, bank, mercantile and Poya holidays from official sources, as open data, a free API, calendar feeds, and Python and JavaScript packages.**

[![CI](https://github.com/Thinuda-GIT/lanka-calendar/actions/workflows/ci.yml/badge.svg)](https://github.com/Thinuda-GIT/lanka-calendar/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/lanka-calendar)](https://pypi.org/project/lanka-calendar/)
[![npm](https://img.shields.io/npm/v/lanka-calendar)](https://www.npmjs.com/package/lanka-calendar)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

![The lanka-calendar website listing 2026 holidays with public, bank and mercantile columns](docs/site.png)

## Why

Every year, developers building payroll, HR, banking, delivery and booking systems for Sri Lanka copy the holiday list by hand from a gazette PDF, and every year someone gets a date wrong. Sri Lanka also has three kinds of holidays (public, bank and mercantile) and a full moon Poya day every month, which most global holiday libraries get wrong or leave out. `lanka-calendar` keeps one checked, sourced copy that everyone can use.

## Features

- **Official sources only.** Every year lists the Central Bank / gazette pages it was copied from and the date it was checked.
- **Public, bank and mercantile** flags on every holiday, plus a `poya` flag for full moon Poya days.
- **Names in English, Sinhala and Tamil**, as published by the Central Bank.
- **Subscribe in Google Calendar, Apple Calendar or Outlook** with one click, and new years appear automatically.
- **Free static API**: JSON, CSV and iCalendar files, no key, no rate limit.
- **Python and JavaScript packages** with zero dependencies that work offline, including working-day maths for payroll and delivery estimates.
- **Never silently wrong**: asking about a year with no data raises an error instead of answering "not a holiday".

## Quick start

### Add the holidays to your calendar

Open the website, **https://thinuda-git.github.io/lanka-calendar**, and click Google Calendar, Apple Calendar or Outlook. Or subscribe to this feed in any calendar app:

```text
https://thinuda-git.github.io/lanka-calendar/api/v1/all.ics
```

### Python

```sh
pip install lanka-calendar
```

```python
from lanka_calendar import is_holiday, next_holiday, add_working_days

is_holiday("2026-12-25")  # True
is_holiday("2026-12-23", kind="mercantile")  # False: Poya days are public and bank holidays only
next_holiday("2026-12-17").name_en  # 'Unduwap Full Moon Poya Day'
add_working_days("2026-12-24", 1)  # datetime.date(2026, 12, 28)
```

### JavaScript / TypeScript

```sh
npm install lanka-calendar
```

```js
import { isHoliday, nextHoliday, addWorkingDays } from "lanka-calendar";

isHoliday("2026-12-25"); // true
nextHoliday({ from: "2026-12-17", kind: "mercantile" }).name_en; // "Christmas Day"
addWorkingDays("2026-12-24", 1); // "2026-12-28"
```

### Plain HTTP

```sh
curl https://thinuda-git.github.io/lanka-calendar/api/v1/2027.json
```

## Usage

### API endpoints

All files are static and served by GitHub Pages under `https://thinuda-git.github.io/lanka-calendar/api/v1/`.

| Path | What it returns |
| --- | --- |
| `years.json` | Years available, with status, checked date and links |
| `{year}.json` | All holidays of a year, with sources |
| `{year}.csv` | The same as CSV (UTF-8 with BOM so Excel shows Sinhala and Tamil correctly) |
| `{year}.ics` | iCalendar file for one year |
| `all.ics` | iCalendar feed for every year, for subscriptions |
| `poya/{year}.json` | Only the full moon Poya days |
| `next.json` | The next holiday of each kind, rebuilt every day |

Each holiday looks like this:

```json
{
  "date": "2026-04-14",
  "name_en": "Sinhala & Tamil New Year Day",
  "name_si": "සිංහල හා දෙමළ අලුත් අවුරුදු දිනය",
  "name_ta": "சிங்கள, தமிழ் புத்தாண்டு",
  "types": ["public", "bank", "mercantile"],
  "poya": false,
  "notes": ""
}
```

### Package functions

The Python and JavaScript packages have the same functions (Python uses `snake_case`, JavaScript `camelCase`).

| Python | JavaScript | What it does |
| --- | --- | --- |
| `years()` | `years()` | Years with data |
| `holidays(year=None, kind=None)` | `holidays({ year, kind })` | List holidays, optionally filtered |
| `holidays_on(date)` | `holidaysOn(date)` | Holidays on a date (a date can have two, e.g. 1 May 2026) |
| `is_holiday(date, kind=None)` | `isHoliday(date, { kind })` | Is the date a holiday (of this kind)? |
| `poya_days(year)` | `poyaDays(year)` | Full moon Poya days |
| `next_holiday(from_date=None, kind=None)` | `nextHoliday({ from, kind })` | Next holiday on or after a date |
| `is_working_day(date, kind="mercantile")` | `isWorkingDay(date, { kind })` | Monday to Friday and not a holiday |
| `add_working_days(date, n, kind="mercantile")` | `addWorkingDays(date, n, { kind })` | Add or subtract working days |
| `sources(year)` | `sources(year)` | Where the data came from |

`kind` is `"public"`, `"bank"` or `"mercantile"`. Use `"mercantile"` for private-sector offices, `"bank"` for banks (note that every Saturday and Sunday is also a bank holiday) and `"public"` for government offices and schools.

## What the three kinds mean

- **Public holiday**: government offices, schools and most public services are closed.
- **Bank holiday**: banks are closed. All Saturdays and Sundays are bank holidays too.
- **Mercantile holiday**: private-sector employees are entitled to a paid day off under the Shop and Office Employees Act. Most Poya days are *not* mercantile holidays.

## How it works

The YAML files in [`data/`](data/) are the only source of truth. [`scripts/build.py`](scripts/build.py) validates them (real dates, sorted, no duplicates, allowed holiday types, NFC Unicode, a source for every year) and then generates the package data and the website. GitHub Actions runs the checks on every change and redeploys the site every day so `next.json` stays current.

## FAQ

**Which years are covered?** 2026 and 2027. New years are added as soon as the government publishes them, usually in the middle of the previous year.

**What happened with Vesak 2026?** The original gazette made 2 May the day after Vesak. On 21 April 2026 the Ministry of Public Administration moved that public holiday to Sunday 31 May. The Central Bank list still shows 2 May as a bank and mercantile holiday, so the data has 2 May as bank and mercantile and 31 May as public, with notes on both.

**Can I rely on this for legal or payroll decisions?** It is copied carefully from official sources and tested, but it comes with no warranty. Always check the official gazette for anything legal.

**I found a mistake.** Please open an issue with a link to the official source. Fixes are released quickly.

## Roadmap

See issues labelled [`roadmap`](https://github.com/Thinuda-GIT/lanka-calendar/issues?q=label%3Aroadmap). Ideas: earlier years, school term dates, an embeddable widget, and a GitHub Action that warns when a deadline falls on a holiday.

## Contributing

The most valuable contribution is adding next year's data when it is gazetted. [CONTRIBUTING.md](CONTRIBUTING.md) explains it step by step.

## License

Code: [MIT](LICENSE). Holiday dates and names are public information published by the Government of Sri Lanka and the Central Bank of Sri Lanka; see the `sources` in each data file.
