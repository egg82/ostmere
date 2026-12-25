// A rule's level as a part of what its store can hold. The server keeps it as an amount; a store with no limit has its levels in items.
import type { View } from "../../shell/screen";
import { itemsSet } from "../../shell/amounts";
import { percent } from "../facts";
import { STEP, typed, WHOLE } from "../shares";
import { leveled, units, UNITS_PER_ITEM, type StoreRule } from "./ruleset";

/** What the store can hold, in engine units. Null: it has no limit, or it isn't on screen. */
export type Cap = number | null;
export type Pair = Pick<StoreRule, "level_units" | "until_units">;

// A store that isn't there or holds nothing has no percent.
export const capOf = (view: View, store: string): Cap => view.stores.find((s) => s.store === store)?.cap || null;

const shareOf = (level: number, cap: number): number => Math.round((level / cap) * WHOLE);
const unitsOf = (share: number, cap: number): number => Math.round((share * cap) / WHOLE);

/** The number the level is read and typed as. */
export const levelText = (level: number, cap: Cap): string => (cap === null ? itemsSet(level) : percent(shareOf(level, cap)));

/** What was typed, in engine units. Null: it isn't a level. */
export function levelTyped(text: string, cap: Cap): number | null {
  if (cap === null) return units(text);
  const share = typed(text);
  return share === null ? null : unitsOf(share, cap);
}

/** The next step up or down from a level, or null at the end. */
export function levelStep(level: number, cap: Cap, way: 1 | -1): number | null {
  const [size, now] = cap === null ? [UNITS_PER_ITEM, level] : [STEP, shareOf(level, cap)];
  const next = way > 0 ? (Math.floor(now / size) + 1) * size : (Math.ceil(now / size) - 1) * size;
  if (next < 0 || (cap !== null && way > 0 && now >= WHOLE)) return null;
  return cap === null ? next : unitsOf(Math.min(WHOLE, next), cap);
}

/** The rule with one level set. A mix's rule comes on past its level (economy/hands/mixes.py, _on), and nothing is past full: there it is a hair under. */
export const withLevel = (when: StoreRule, which: keyof Pair, to: number, cap: Cap): StoreRule =>
  leveled(when, which, cap === null ? to : Math.min(to, when.over ? cap - 1 : cap));

/** Where a new rule starts, as today's do (game/condition/storerule.ts, defaultRule): under a quarter until three quarters, or full until half. */
export function firstLevels(over: boolean, cap: number): Pair {
  return over ? { level_units: cap - 1, until_units: unitsOf(5000, cap) } : { level_units: unitsOf(2500, cap), until_units: unitsOf(7500, cap) };
}

/** The same percents of another limit. */
export function rescaled(pair: Pair, over: boolean, from: number, to: number): Pair {
  const top = over ? to - 1 : to;
  const at = (level: number): number => Math.min(top, unitsOf(shareOf(level, from), to));
  return { level_units: at(pair.level_units), until_units: at(pair.until_units) };
}
