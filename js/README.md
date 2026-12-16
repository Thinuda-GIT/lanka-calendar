# lanka-calendar

Sri Lankan public, bank, mercantile and Poya holidays from official sources, with names in English, Sinhala and Tamil. Zero dependencies; the data is bundled, so it works offline.

```sh
npm install lanka-calendar
```

```js
import { isHoliday, nextHoliday, poyaDays, addWorkingDays } from "lanka-calendar";

isHoliday("2026-12-25"); // true
isHoliday("2026-12-23", { kind: "mercantile" }); // false (Poya days are public and bank holidays)
nextHoliday({ from: "2026-12-17" }).name_en; // "Unduwap Full Moon Poya Day"
poyaDays(2027).map((h) => h.date);
addWorkingDays("2026-12-24", 1); // "2026-12-28"
```

Asking about a year that has no data raises an error instead of answering "not a holiday".

Full documentation, the data sources, a free JSON / CSV / iCalendar API and calendar subscriptions: **https://github.com/Thinuda-GIT/lanka-calendar**

MIT license.
