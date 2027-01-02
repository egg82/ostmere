// What the list of stores is made of (SC46): which store is a row, which of two marks it has and where it stands. Nothing here touches the page.
import type { Wire } from "../../api/reset";
import { heldAt, UNITS_PER_ITEM } from "../shell/amounts";
import { TOWN } from "../places/town";
import type { View } from "../shell/screen";
import { wastes } from "../work/facts";
import { rateOf, type Store } from "./rates";

export type Waste = Wire["Waste"];

export const placeOf = (s: Store): string => s.at_place?.id ?? TOWN;

/** An outpost has stores of the town's names. */
export const keyOf = (s: Store): string => `${s.at_place?.id ?? ""}/${s.store}`;

export const emptyAt = (s: Store, now: number): boolean => s.now !== null && heldAt(s.now, now) <= 0;
export const fullAt = (s: Store, now: number): boolean => s.now !== null && s.cap !== null && heldAt(s.now, now) >= s.cap;

/** Empty, and something draws on it. */
export const drawnOn = (s: Store, now: number): boolean =>
  emptyAt(s, now) && (s.wants.length > 0 || s.drains.some((d) => d.gets_none) || s.sources.some((x) => x.rate < 0));

/** What each job makes that this full store has no room for, over everybody's day. */
export function wasteAt(view: View, s: Store, now: number): Waste[] {
  if (!fullAt(s, now)) return [];
  const there = (card: string): string => view.cards.find((c) => c.card === card)?.at_place?.id ?? TOWN;
  return wastes(view).filter((w) => w.store === s.store && there(w.card) === placeOf(s));
}

/** The entries of Next that hold a whole one of it or more. */
export const heldOf = (s: Store): Store["held_by"] => s.held_by.filter((h) => h.units >= UNITS_PER_ITEM);

/** Something changes it, Next holds some of it or a part of it is kept, so it is a row to press. */
export const changes = (view: View, s: Store, now: number): boolean => s.now !== null && (heldOf(s).length > 0 || s.kept !== null
  || !s.find && (s.now.rate !== 0 || s.sources.length > 0 || s.wants.length > 0 || s.drains.some((d) => d.gets_none) || wasteAt(view, s, now).length > 0));

/** Empty and drawn on, falling or to run out, wasting, rising, the rest; and within falling and rising the soonest first. */
function rank(view: View, s: Store, now: number): [number, number] {
  const rate = rateOf(s);
  if (drawnOn(s, now)) return [0, 0];
  // one that rises between two carts has a time it runs out, and its row says that one
  if (rate < 0 || (s.empties_at !== null && !fullAt(s, now))) return [1, s.empties_at ?? Number.MAX_SAFE_INTEGER];
  if (wasteAt(view, s, now).length > 0) return [2, 0];
  if (rate > 0) return [3, s.fills_at ?? Number.MAX_SAFE_INTEGER];
  return [4, 0];
}

/** The keys of the rows, in order, and of the still ones, in the server's. */
export interface Order { rows: string[]; still: string[] }

export function orderOf(view: View, stores: readonly Store[], now: number): Order {
  const rows = stores.filter((s) => changes(view, s, now)).map((s) => ({ key: keyOf(s), at: rank(view, s, now) }));
  rows.sort((a, b) => a.at[0] - b.at[0] || a.at[1] - b.at[1]);
  return { rows: rows.map((r) => r.key), still: findsLast(stores, stores.filter((s) => !changes(view, s, now)).map(keyOf)) };
}

function findsLast(stores: readonly Store[], keys: string[]): string[] {
  const finds = new Set(stores.filter((s) => s.find).map(keyOf));
  return [...keys.filter((k) => !finds.has(k)), ...keys.filter((k) => finds.has(k))];
}

/** The order as it was taken, less what has gone, with what has come since at the end of its list. */
export function kept(order: Order, view: View, stores: readonly Store[], now: number): Order {
  const there = new Set(stores.map(keyOf)), had = new Set([...order.rows, ...order.still]);
  const came = orderOf(view, stores.filter((s) => !had.has(keyOf(s))), now);
  return { rows: [...order.rows.filter((k) => there.has(k)), ...came.rows], still: findsLast(stores, [...order.still.filter((k) => there.has(k)), ...came.still]) };
}

/** What the player saves that takes the order anew: the mixes and the rules. */
export const savedBy = (view: View): string =>
  JSON.stringify([view.mixes.map((m) => [m.mix, m.parts.map((p) => [p.kind === "card" ? p.card : p.mix, p.share])]), view.days.map((d) => [d.owner, d.active, d.rules])]);
