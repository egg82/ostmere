// Amounts as the player reads them. The wire counts in engine units (app/ashfall_app/engine/core/units.py, QUANTITY_SCALE).
const UNITS_PER_ITEM = 3_600_000;

/** Items, to one place at most, with no sign: the words around it say which way it went. */
export function items(units: number): string {
  return String(Math.round((Math.abs(units) / UNITS_PER_ITEM) * 10) / 10);
}

/** What the player has, never said to be more than it is. */
export function itemsHeld(units: number): string {
  return String(Math.floor((units / UNITS_PER_ITEM) * 10) / 10);
}

/** What something takes or what is missing, never said to be less than it is: a short store is never short of 0. */
export function itemsNeeded(units: number): string {
  return String(Math.ceil((units / UNITS_PER_ITEM) * 10) / 10);
}

const LIST = new Intl.ListFormat("en");
/** Names joined with commas and an "and". */
export const listed = (names: readonly string[]): string => LIST.format(names);
