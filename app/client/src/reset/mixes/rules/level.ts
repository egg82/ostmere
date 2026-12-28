// A rule's two marks on a store (SC75): each an amount or a share of what the store can hold, by itself, as the server keeps them.
import type { ScreenContext, View } from "../../shell/screen";
import { itemsSet, UNITS_PER_ITEM } from "../../shell/amounts";
import { percent } from "../facts";
import { STEP, WHOLE } from "../shares";
import type { Mark, StoreRule } from "./ruleset";

/** What the store can hold, in engine units. Null: it has no limit, or it isn't on screen. */
export type Cap = number | null;
export type Unit = Mark["kind"];
export type Which = "comes_on" | "lets_go";

// A store that isn't there or holds nothing has no percent.
export const capOf = (view: View, store: string): Cap => view.stores.find((s) => s.store === store)?.cap || null;

export const valueOf = (mark: Mark): number => (mark.kind === "units" ? mark.units : mark.share);
const markOf = (kind: Unit, value: number): Mark => (kind === "units" ? { kind, units: value } : { kind, share: value });

/** Where a mark stands in the store, in engine units. An amount past the limit counts as full. Null: a share with no limit to take it of. */
function amountOf(mark: Mark, cap: Cap): number | null {
  if (mark.kind === "units") return cap === null ? mark.units : Math.min(mark.units, cap);
  return cap === null ? null : (mark.share / WHOLE) * cap;
}

/** The mark as one unit says it: the kept one as it is set, the other in whole percents or in tenths of an item. */
export function markIn(mark: Mark, unit: Unit, cap: Cap): number | null {
  if (mark.kind === unit) return valueOf(mark);
  const amount = amountOf(mark, cap);
  if (amount === null || cap === null) return null;
  return unit === "share" ? Math.min(WHOLE, Math.round((amount / cap) * 100) * 100) : Math.round(amount / (UNITS_PER_ITEM / 10)) * (UNITS_PER_ITEM / 10);
}

/** A mark as it is read. An amount past the limit reads 100% as a share, and itself as an amount. */
export const markText = (kind: Unit, value: number): string => (kind === "units" ? itemsSet(value) : `${percent(value)}%`);

/** Where the rule lets go, in the kind that its first mark is kept in. An amount past the limit is the limit. Null: a share of a store with no limit. */
export function goesAt({ comes_on, lets_go }: StoreRule, cap: Cap): string | null {
  const unit = cap === null ? "units" : comes_on.kind;
  const at = markIn(lets_go.kind === "units" && cap !== null ? { ...lets_go, units: Math.min(lets_go.units, cap) } : lets_go, unit, cap);
  return at === null ? null : markText(unit, at);
}

/** A rule's two marks, as its row says them. */
export const ruleMarks = (ctx: ScreenContext, on: StoreRule): string =>
  ctx.word(on.over ? "rule_over" : "rule_under", { n: markText(on.comes_on.kind, valueOf(on.comes_on)), m: markText(on.lets_go.kind, valueOf(on.lets_go)) });

/** Whether the mark can be this: inside the store, above nothing where it starts a rule that waits under, and on its own side of the other. */
export function fits(when: StoreRule, which: Which, mark: Mark, cap: Cap): boolean {
  const value = valueOf(mark);
  if (!Number.isFinite(value) || value < 0 || (mark.kind === "share" ? value > WHOLE : cap !== null && value > cap)) return false;
  if (which === "comes_on" && !when.over && value <= 0) return false;
  const a = amountOf(mark, cap), b = amountOf(which === "comes_on" ? when.lets_go : when.comes_on, cap);
  if (a === null || b === null) return true;
  return !when.over === (which === "comes_on") ? a < b : a > b;
}

const same = (a: Mark, b: Mark): boolean => a.kind === b.kind && valueOf(a) === valueOf(b);

/** The rule's marks with this one set. Where its "until" follows, it goes along with the mark that starts it. Null: they can't be so. */
export function marked(when: StoreRule, which: Which, mark: Mark, cap: Cap, follows: boolean): StoreRule | null {
  const along = follows && which === "comes_on" ? { lets_go: untilFrom(when.over, mark, cap) } : {};
  const next = { ...when, ...along, [which]: mark };
  return fits(next, which, mark, cap) ? next : null;
}

/** The next step of a mark, an item or five percent, or null where it can go no further. */
export function stepped(when: StoreRule, which: Which, way: 1 | -1, cap: Cap, follows: boolean): Mark | null {
  const mark = when[which], by = mark.kind === "units" ? UNITS_PER_ITEM : STEP;
  // one past the limit steps down from the limit, which is what it counts as
  const from = mark.kind === "units" && cap !== null && way < 0 ? Math.min(mark.units, Math.ceil(cap / by) * by) : valueOf(mark);
  const next = markOf(mark.kind, way > 0 ? (Math.floor(from / by) + 1) * by : (Math.ceil(from / by) - 1) * by);
  return marked(when, which, next, cap, follows) ? next : null;
}

/** The same place kept as the other unit. */
export function turned(mark: Mark, unit: Unit, cap: Cap): Mark | null {
  const value = markIn(mark, unit, cap);
  return value === null ? null : markOf(unit, value);
}

/** What was typed, as a mark of this unit, or null where it isn't a number. */
export function typedMark(text: string, unit: Unit): Mark | null {
  const n = Number(text.trim().replace(/%$/, "").replace(",", "."));
  if (text.trim() === "" || !Number.isFinite(n)) return null;
  return markOf(unit, Math.round(n * (unit === "units" ? UNITS_PER_ITEM : 100)));
}

const items = (n: number): Mark => ({ kind: "units", units: n * UNITS_PER_ITEM });
const share = (bp: number): Mark => ({ kind: "share", share: bp });

/** Where each "until" starts in a rule that waits on two things: this far past the mark that starts it. That a rule lets go no nearer
 * than one whole thing is the engine's to see to; a store with no limit takes the same part of the number, one thing at least. */
const APART = 1000;

function untilFrom(over: boolean, at: Mark, cap: Cap): Mark {
  const way = over ? -1 : 1;
  if (at.kind === "units" && cap === null) {
    const gap = Math.max(1, Math.ceil(at.units / UNITS_PER_ITEM * (APART / WHOLE))) * UNITS_PER_ITEM;
    return { kind: "units", units: Math.max(0, at.units + way * gap) };
  }
  if (cap === null) return at;
  const start = at.kind === "share" ? at.share : (at.units / cap) * WHOLE;
  const to = start + way * APART;
  // to a whole percent, on the far side
  const whole = (over ? Math.floor(to / 100 + 1e-6) : Math.ceil(to / 100 - 1e-6)) * 100;
  return share(Math.min(WHOLE, Math.max(0, whole)));
}

/** Whether "until" still stands where it was put: at the two things' place, or at the one thing's. */
export const untouched = (when: StoreRule, cap: Cap): boolean =>
  same(when.lets_go, untilFrom(when.over, when.comes_on, cap)) || same(when.lets_go, firstMarks(when.over, cap).lets_go);

/** An "until" the player never set, moved to where it starts in a rule that waits on two things. */
export function apart(when: StoreRule, cap: Cap): StoreRule {
  const next = { ...when, lets_go: untilFrom(when.over, when.comes_on, cap) };
  return untouched(when, cap) && fits(next, "lets_go", next.lets_go, cap) ? next : when;
}

/** Where a new rule starts: under 1 until 100%, or at or over 100% until 50%. A store with no limit has numbers alone. */
export function firstMarks(over: boolean, cap: Cap): Pick<StoreRule, "comes_on" | "lets_go"> {
  if (cap === null) return over ? { comes_on: items(2), lets_go: items(1) } : { comes_on: items(1), lets_go: items(2) };
  return over ? { comes_on: share(WHOLE), lets_go: share(5000) } : { comes_on: items(1), lets_go: share(WHOLE) };
}
