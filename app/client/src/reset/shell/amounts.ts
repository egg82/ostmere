// Amounts as the player reads them. The wire counts in engine units (app/ashfall_app/engine/core/units.py, QUANTITY_SCALE).
import type { Wire } from "../../api/reset";

export const UNITS_PER_ITEM = 3_600_000;

/** A moving amount at a moment of the story's clock (shell/clock.ts), held at its limit once there. */
export function heldAt(m: Wire["Motion"], now: number): number {
  const moved = m.value + m.rate * (now - m.since);
  return m.limit === null ? moved : m.rate < 0 ? Math.max(m.limit, moved) : Math.min(m.limit, moved);
}

// A thing is said in whole ones, as today's page says it: what there is rounded down, what is needed rounded up.
const whole = (units: number, round: (n: number) => number): string => String(round(Math.abs(units) / UNITS_PER_ITEM));

/** What there is, has come or was got, never said to be more than it is. */
export const itemsHeld = (units: number): string => whole(units, Math.floor);

/** What something takes or what is missing, never said to be less than it is: a short store is never short of 0. */
export const itemsNeeded = (units: number): string => whole(units, Math.ceil);

/** A store's count as it is said. One that the view has as rounded up says 0 only when none is left. */
export const itemsStored = (store: Wire["Store"] | undefined, units: number): string => (store?.rounded_up ? itemsNeeded : itemsHeld)(units);

/** A thing's name beside a number, by the number as it is shown. */
export const nameFor = (a: { name: string; one: string | null }, shown: string): string => (shown === "1" ? a.one ?? a.name : a.name);

export interface Gain { readonly out: boolean; readonly n: string; readonly item: string }
/** What has gone into the stores, or out of them, as it is said. What comes to no whole thing isn't. */
export const gains = (stores: readonly Wire["Store"][], amounts: readonly Wire["Amount"][]): Gain[] => amounts.flatMap((a) => {
  const n = a.units < 0 ? itemsNeeded(a.units) : itemsStored(stores.find((s) => s.store === a.store), a.units);
  return n === "0" ? [] : [{ out: a.units < 0, n, item: nameFor(a, n) }];
});

/** A rule's level, as the player set it: it is typed and read back, parts and all. */
export const itemsSet = (units: number): string => String(Math.ceil((units / UNITS_PER_ITEM) * 10) / 10);

/** Moving, but by less than the two places a rate is written to. */
export const underWritten = (units: number): boolean => units !== 0 && Math.abs(units) < UNITS_PER_ITEM / 100;

/** So many an hour, without a sign: a rate is not a count of things. One place, two where one would read nought, and
 * "<0.01" under that, since nothing that moves reads as nought. */
export function itemsRate(units: number): string {
  if (underWritten(units)) return "<0.01";
  const n = Math.abs(units) / UNITS_PER_ITEM;
  const at = Math.round(n * 10) > 0 ? 10 : 100;
  return String(Math.round(n * at) / at);
}

const LIST = new Intl.ListFormat("en");
/** Names joined with commas and an "and". */
export const listed = (names: readonly string[]): string => LIST.format(names);
/** Words that can stand alone, where they stand inside a line. */
export const small = (words: string): string => words.charAt(0).toLowerCase() + words.slice(1);
/** Somebody's name inside a sentence: the player is "you" there, and "You" only where it opens one or stands alone. */
export const inside = (who: { id: string; name: string }): string => (who.id === "player" ? small(who.name) : who.name);
