import assert from "node:assert/strict";
import { test } from "node:test";
import {
  UnsupportedYearError,
  addWorkingDays,
  holidays,
  holidaysOn,
  isHoliday,
  isWorkingDay,
  nextHoliday,
  poyaDays,
  sources,
  years,
} from "../index.js";

test("lists years and sources", () => {
  assert.deepEqual(years(), [2026, 2027]);
  assert.match(sources(2027)[0].url, /^https:\/\/www\.cbsl\.gov\.lk\//);
  assert.throws(() => sources(1999), UnsupportedYearError);
});

test("knows the holidays", () => {
  assert.equal(isHoliday("2026-12-25"), true);
  assert.equal(isHoliday(new Date(2027, 1, 4), { kind: "mercantile" }), true);
  assert.equal(isHoliday("2026-12-24"), false);
});

test("Poya days are public and bank holidays", () => {
  assert.equal(poyaDays(2026).length, 13);
  assert.equal(poyaDays(2027).length, 12);
  for (const h of poyaDays(2026)) {
    assert.deepEqual([...h.types], ["public", "bank"]);
  }
});

test("handles two holidays on one day and the 2026 Vesak change", () => {
  assert.equal(holidaysOn("2026-05-01").length, 2);
  assert.equal(isHoliday("2026-05-02", { kind: "public" }), false);
  assert.equal(isHoliday("2026-05-02", { kind: "bank" }), true);
  assert.equal(isHoliday("2026-05-31", { kind: "public" }), true);
});

test("filters by year and kind", () => {
  assert.equal(holidays({ year: 2027, kind: "mercantile" }).length, 8);
  assert.equal(holidays().length, holidays({ year: 2026 }).length + holidays({ year: 2027 }).length);
  assert.throws(() => holidays({ kind: "weekend" }), /kind must be/);
});

test("refuses years without data instead of answering false", () => {
  assert.throws(() => isHoliday("2030-01-01"), /Supported years: 2026, 2027/);
});

test("validates dates", () => {
  assert.throws(() => isHoliday("25/12/2026"), /YYYY-MM-DD/);
  assert.throws(() => isHoliday("2026-02-30"), /YYYY-MM-DD/);
  assert.throws(() => isHoliday(new Date("nope")), /Invalid Date/);
});

test("finds the next holiday", () => {
  assert.equal(nextHoliday({ from: "2026-12-17" }).date, "2026-12-23");
  assert.equal(nextHoliday({ from: "2026-12-17", kind: "mercantile" }).name_en, "Christmas Day");
  assert.equal(nextHoliday({ from: "2026-12-26" }).date, "2027-01-15");
  assert.equal(nextHoliday({ from: "2027-12-26" }), null);
  assert.equal(nextHoliday({ from: "2020-01-01" }).date, "2026-01-03");
  const n = nextHoliday();
  assert.ok(n === null || typeof n.date === "string");
});

test("counts working days", () => {
  assert.equal(isWorkingDay("2026-12-24"), true);
  assert.equal(isWorkingDay("2026-12-25"), false);
  assert.equal(isWorkingDay("2026-12-26"), false);
  assert.equal(isWorkingDay("2026-12-23"), true);
  assert.equal(isWorkingDay("2026-12-23", { kind: "bank" }), false);
  assert.equal(addWorkingDays("2026-12-24", 1), "2026-12-28");
  assert.equal(addWorkingDays("2026-12-28", -1), "2026-12-24");
  assert.throws(() => addWorkingDays("2026-12-28", 1.5), /whole number/);
});

test("holiday objects cannot be changed by accident", () => {
  const h = holidaysOn("2026-12-25")[0];
  assert.equal(h.provisional, false);
  assert.throws(() => {
    "use strict";
    h.name_en = "x";
  });
});
