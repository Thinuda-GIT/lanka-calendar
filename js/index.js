// Sri Lankan public, bank, mercantile and Poya holidays from official sources.
// The data is bundled, so everything works offline.
import data from "./data.json" with { type: "json" };

/** @typedef {"public" | "bank" | "mercantile"} Kind */
/**
 * @typedef {object} Holiday
 * @property {string} date ISO date, e.g. "2026-12-25"
 * @property {string} name_en
 * @property {string} name_si
 * @property {string} name_ta
 * @property {Kind[]} types
 * @property {boolean} poya
 * @property {string} notes
 * @property {boolean} provisional true when the year is not yet confirmed by an official source
 */

const KINDS = ["public", "bank", "mercantile"];

/** @type {Map<number, {status: string, sources: {title: string, url: string}[], holidays: Holiday[]}>} */
const byYear = new Map(
  data.years.map((y) => [
    y.year,
    {
      status: y.status,
      sources: y.sources,
      holidays: y.holidays.map((h) => Object.freeze({ ...h, provisional: y.status !== "official" })),
    },
  ]),
);

/** Thrown when asking about a year that has no data, instead of silently answering false. */
export class UnsupportedYearError extends Error {
  constructor(year) {
    super(`No holiday data for ${year}. Supported years: ${years().join(", ")}.`);
    this.name = "UnsupportedYearError";
  }
}

function pad(n) {
  return String(n).padStart(2, "0");
}

/**
 * Normalise a date to "YYYY-MM-DD". Date objects use their local calendar date.
 * @param {Date | string} value
 */
function toIso(value) {
  if (value instanceof Date) {
    if (Number.isNaN(value.getTime())) throw new TypeError("Invalid Date");
    return `${value.getFullYear()}-${pad(value.getMonth() + 1)}-${pad(value.getDate())}`;
  }
  if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value)) {
    const [y, m, d] = value.split("-").map(Number);
    const check = new Date(Date.UTC(y, m - 1, d));
    if (check.getUTCMonth() === m - 1 && check.getUTCDate() === d) return value;
  }
  throw new TypeError(`${JSON.stringify(value)} is not a date. Use a Date or "YYYY-MM-DD".`);
}

function checkKind(kind) {
  if (kind !== undefined && kind !== null && !KINDS.includes(kind)) {
    throw new TypeError(`kind must be one of ${KINDS.join(", ")}, got ${JSON.stringify(kind)}`);
  }
}

function yearData(year) {
  const y = byYear.get(year);
  if (!y) throw new UnsupportedYearError(year);
  return y;
}

/** Years that have data, oldest first. @returns {number[]} */
export function years() {
  return [...byYear.keys()].sort((a, b) => a - b);
}

/** The official sources a year's data was taken from. */
export function sources(year) {
  return yearData(year).sources.map((s) => ({ ...s }));
}

/**
 * All holidays, optionally for one year and/or one kind.
 * @param {{year?: number, kind?: Kind}} [options]
 * @returns {Holiday[]}
 */
export function holidays(options = {}) {
  checkKind(options.kind);
  const chosen = options.year !== undefined ? [options.year] : years();
  return chosen
    .flatMap((y) => yearData(y).holidays)
    .filter((h) => !options.kind || h.types.includes(options.kind));
}

/** Every holiday on a date (usually zero or one). @returns {Holiday[]} */
export function holidaysOn(date) {
  const iso = toIso(date);
  return yearData(Number(iso.slice(0, 4))).holidays.filter((h) => h.date === iso);
}

/**
 * True if the date is a holiday of the given kind (any kind when omitted).
 * Throws UnsupportedYearError for years without data.
 * @param {Date | string} date
 * @param {{kind?: Kind}} [options]
 */
export function isHoliday(date, options = {}) {
  checkKind(options.kind);
  return holidaysOn(date).some((h) => !options.kind || h.types.includes(options.kind));
}

/** Full moon Poya days of a year. @returns {Holiday[]} */
export function poyaDays(year) {
  return yearData(year).holidays.filter((h) => h.poya);
}

/**
 * The first holiday on or after a date (default: today), or null when the data runs out.
 * @param {{from?: Date | string, kind?: Kind}} [options]
 * @returns {Holiday | null}
 */
export function nextHoliday(options = {}) {
  checkKind(options.kind);
  const start = toIso(options.from ?? new Date());
  for (const y of years()) {
    if (y < Number(start.slice(0, 4))) continue;
    const found = byYear
      .get(y)
      .holidays.find((h) => h.date >= start && (!options.kind || h.types.includes(options.kind)));
    if (found) return found;
  }
  return null;
}

function dayOfWeek(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).getUTCDay();
}

/**
 * True for Monday to Friday when the date is not a holiday of the given kind.
 * Use "mercantile" for private offices (default), "bank" for banks, "public" for government.
 * @param {Date | string} date
 * @param {{kind?: Kind}} [options]
 */
export function isWorkingDay(date, options = {}) {
  const iso = toIso(date);
  const dow = dayOfWeek(iso);
  return dow !== 0 && dow !== 6 && !isHoliday(iso, { kind: options.kind ?? "mercantile" });
}

/**
 * Move forward (or backward for a negative number) by working days. Returns "YYYY-MM-DD".
 * @param {Date | string} date
 * @param {number} days
 * @param {{kind?: Kind}} [options]
 */
export function addWorkingDays(date, days, options = {}) {
  if (!Number.isInteger(days)) throw new TypeError("days must be a whole number");
  const [y, m, d] = toIso(date).split("-").map(Number);
  const cursor = new Date(Date.UTC(y, m - 1, d));
  const step = days >= 0 ? 1 : -1;
  let remaining = Math.abs(days);
  while (remaining > 0) {
    cursor.setUTCDate(cursor.getUTCDate() + step);
    const iso = cursor.toISOString().slice(0, 10);
    if (isWorkingDay(iso, options)) remaining -= 1;
  }
  return cursor.toISOString().slice(0, 10);
}
