# lanka-calendar

Sri Lankan public, bank, mercantile and Poya holidays from official sources, with names in English, Sinhala and Tamil. Zero dependencies; the data is bundled, so it works offline.

```sh
pip install lanka-calendar
```

```python
from lanka_calendar import is_holiday, next_holiday, poya_days, add_working_days

is_holiday("2026-12-25")  # True
is_holiday("2026-12-23", kind="mercantile")  # False (Poya days are public and bank holidays)
next_holiday("2026-12-17").name_en  # "Unduwap Full Moon Poya Day"
[h.date.isoformat() for h in poya_days(2027)][:3]
add_working_days("2026-12-24", 1)  # datetime.date(2026, 12, 28)
```

Asking about a year that has no data raises an error instead of answering "not a holiday".

Full documentation, the data sources, a free JSON / CSV / iCalendar API and calendar subscriptions: **https://github.com/Thinuda-GIT/lanka-calendar**

MIT license.
