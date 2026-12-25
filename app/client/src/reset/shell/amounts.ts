// Amounts as the player reads them. The wire counts in engine units (app/ashfall_app/engine/core/units.py, QUANTITY_SCALE).
import type { Wire } from "../../api/reset";

export const UNITS_PER_ITEM = 3_600_000;

/** A moving amount at a moment of the story's clock (shell/clock.ts), held at its limit once there. */
export function heldAt(m: Wire["Motion"], now: number): number {
  const moved = m.value + m.rate * (now - m.since);
  return m.limit === null ? moved : m.rate < 0 ? Math.max(m.limit, moved) : Math.min(m.limit, moved);
}

/** Items an hour, with its sign. */
export const perHour = (rate: number): number => (rate * 3600) / UNITS_PER_ITEM;

// A thing is said in whole ones, as today's page says it: what there is rounded down, what is needed rounded up.
const whole = (units: number, round: (n: number) => number): string => String(round(Math.abs(units) / UNITS_PER_ITEM));

/** What there is, has come or was got, never said to be more than it is. */
export const itemsHeld = (units: number): string => whole(units, Math.floor);

/** What something takes or what is missing, never said to be less than it is: a short store is never short of 0. */
export const itemsNeeded = (units: number): string => whole(units, Math.ceil);

/** A thing's name beside a number, by the number as it is shown. */
export const nameFor = (a: { name: string; one: string | null }, shown: string): string => (shown === "1" ? a.one ?? a.name : a.name);

/** A rule's level, as the player set it: it is typed and read back, parts and all. */
export const itemsSet = (units: number): string => String(Math.ceil((units / UNITS_PER_ITEM) * 10) / 10);

/** So many an hour, to one place: a rate is not a count of things. */
export const itemsRate = (units: number): string => String(Math.round((units / UNITS_PER_ITEM) * 10) / 10);

const LIST = new Intl.ListFormat("en");
/** Names joined with commas and an "and". */
export const listed = (names: readonly string[]): string => LIST.format(names);
