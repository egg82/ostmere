// A store's figures, from the view and the clock alone. Nothing here touches the page.
import type { Wire } from "../../api/reset";
import { heldAt, perHour } from "../shell/amounts";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";

export type Store = Wire["Store"];

/** How long what a store holds lasts, and the shape drawn before it. */
export interface Lasts { text: string; shape: "full" | "empty" | "falling" | "rising" }

const cut = (rate: number, places: number): number => Math.sign(rate) * Math.round(Math.abs(perHour(rate)) * 10 ** places);

/** The fewest decimals at which the list, as it is written, adds up to the rate as it is written, and nothing that moves
 * reads as nought. Three always do: a rate is whole thousandths of an item an hour. `then` is what the rate would be. */
function decimals(store: Store, then: number): number {
  const rates = store.sources.map((s) => s.rate), whole = store.now?.rate ?? 0;
  const holds = (d: number): boolean => rates.reduce((sum, r) => sum + cut(r, d), 0) === cut(whole, d)
    && [whole, then, ...rates].every((r) => r === 0 || cut(r, d) !== 0) && (then === whole || cut(then, d) !== cut(whole, d));
  return [1, 2].find(holds) ?? 3;
}

/** Writes any of this store's rates, with its sign, all to the same place. */
export function rateWriter(store: Store, then = store.now?.rate ?? 0): (rate: number) => string {
  const d = decimals(store, then);
  return (rate) => {
    const n = cut(rate, d);
    return `${n > 0 ? "+" : n < 0 ? "\u2212" : ""}${Math.abs(n) / 10 ** d}`;
  };
}

/** Null: it is steady, nothing stops it, its rate is about to change, or nobody has counted it. */
export function lasts(ctx: ScreenContext, store: Store): Lasts | null {
  if (!store.now) return null;
  const now = ctx.now(), have = heldAt(store.now, now);
  if (store.cap !== null && have >= store.cap) return { text: ctx.word("full"), shape: "full" };
  if (have <= 0) return { text: ctx.word("store_empty"), shape: "empty" };
  if (store.untimed) return null;
  if (store.empties_at !== null) return { text: ctx.word("empties", { d: span(store.empties_at - now) }), shape: "falling" };
  if (store.fills_at !== null) return { text: ctx.word("fills", { d: span(store.fills_at - now) }), shape: "rising" };
  return null;
}

/** The one store that the closed head names: one that is out while something draws on it, then the one that is out soonest,
 * then a full one that something still feeds. */
export function pressing(ctx: ScreenContext, view: View): Store | null {
  const at = (shape: Lasts["shape"]): Store[] => view.stores.filter((s) => lasts(ctx, s)?.shape === shape);
  return at("empty").find((s) => s.sources.some((x) => x.rate < 0))
    ?? at("falling").sort((a, b) => a.empties_at! - b.empties_at!)[0]
    ?? at("full").find((s) => view.days.some((d) => d.full.some((w) => w.store === s.store))) ?? null;
}

/** The camp's store has come to its next level since the view was sent. Held, it stops short of it. */
const levelled = ({ at, camp }: View, now: number): boolean =>
  camp !== null && camp.level_to !== null && heldAt(camp.now, at) < camp.level_to && heldAt(camp.now, now) >= camp.level_to;

/** A skill that was short of its next level when the view was sent has come to it. */
const learned = (view: View, now: number): boolean =>
  view.skills.some((s) => s.level_to !== null && heldAt(s.now, view.at) < s.level_to && heldAt(s.now, now) >= s.level_to);

/** A store has filled or run out since the view was sent, the camp or a skill has come to a level, or what the countdown counts to has come, so what the view says may have changed. */
export const turned = (view: View, now: number): boolean =>
  view.stores.some((s) => [s.fills_at, s.empties_at].some((t) => t !== null && t > view.at && t <= now)) || levelled(view, now) || learned(view, now)
  || view.coming !== null && view.coming.at > view.at && view.coming.at <= now;
