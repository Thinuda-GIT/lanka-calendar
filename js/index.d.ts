export type Kind = "public" | "bank" | "mercantile";

export interface Holiday {
  /** ISO date, e.g. "2026-12-25". */
  readonly date: string;
  readonly name_en: string;
  readonly name_si: string;
  readonly name_ta: string;
  readonly types: readonly Kind[];
  readonly poya: boolean;
  readonly notes: string;
  /** True when the year is not yet confirmed by an official source. */
  readonly provisional: boolean;
}

export type DateInput = Date | string;

/** Thrown when asking about a year that has no data. */
export class UnsupportedYearError extends Error {}

export function years(): number[];
export function sources(year: number): { title: string; url: string }[];
export function holidays(options?: { year?: number; kind?: Kind }): Holiday[];
export function holidaysOn(date: DateInput): Holiday[];
export function isHoliday(date: DateInput, options?: { kind?: Kind }): boolean;
export function poyaDays(year: number): Holiday[];
export function nextHoliday(options?: { from?: DateInput; kind?: Kind }): Holiday | null;
export function isWorkingDay(date: DateInput, options?: { kind?: Kind }): boolean;
export function addWorkingDays(date: DateInput, days: number, options?: { kind?: Kind }): string;
