# Contributing to lanka-calendar

Thank you for helping keep Sri Lanka's holiday data correct!

## Set up

You need Python 3.10+ and Node.js 20+ (22+ to run `npm run coverage`).

```sh
git clone https://github.com/Thinuda-GIT/lanka-calendar.git
cd lanka-calendar
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python scripts/build.py       # validate data and build everything
python -m pytest tests        # build script tests
(cd python && python -m pytest)   # Python package tests
(cd js && npm test)               # JavaScript package tests
```

## Adding a new year

The government publishes next year's holidays in a Gazette Extraordinary, usually in the middle of the year, and the Central Bank of Sri Lanka then publishes the same list in English, Sinhala and Tamil.

1. Copy the newest file in `data/` to `data/<year>.yaml` and change `year`.
2. Set `status: official` only if you copied from an official source. If the list is not published yet and you are working from a news report, use `status: provisional` (Sinhala and Tamil names are then optional, and the site shows a warning).
3. Replace `sources` with the official pages you used (Central Bank English, Sinhala and Tamil pages, and the gazette if you can link it). Set `checked_on` to today.
4. Enter every holiday in date order. Copy names exactly as published. For each one set `types` from the B / P / M letters on the Central Bank page (B = bank, P = public, M = mercantile) and `poya: true` for full moon Poya days.
5. If the official pages disagree with each other or the government changes a date later, follow the most recent official notice and explain it in `notes`.
6. Run `python scripts/build.py`. It refuses data that breaks a rule and tells you what to fix.
7. Update the year lists in the tests (`years()` is checked) and `CHANGELOG.md`.
8. Open a pull request. In the description, link the sources and say how you checked the dates.

### Pull request checklist for data changes

- [ ] Every date checked against an official source, not a news article
- [ ] Types (public / bank / mercantile) match the B / P / M letters
- [ ] Sinhala and Tamil names copied from the Central Bank pages
- [ ] `checked_on` updated
- [ ] `python scripts/build.py` passes and generated files are committed

## Code changes

Keep the Python and JavaScript packages in step: if you add a function to one, add it to the other with the same behaviour and tests. Both packages must keep 100% test coverage on their lookup functions.

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).
