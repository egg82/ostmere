// Amounts as the player reads them. The wire counts in engine units (app/ashfall_app/engine/core/units.py, QUANTITY_SCALE).
const UNITS_PER_ITEM = 3_600_000;

/** Items, to one place at most, with no sign: the words around it say which way it went. */
export function items(units: number): string {
  return String(Math.round((Math.abs(units) / UNITS_PER_ITEM) * 10) / 10);
}
