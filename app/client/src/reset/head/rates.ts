// A store's figures, from the view and the clock alone. Nothing here touches the page.
import type { Wire } from "../../api/reset";
import { heldAt, itemsRate } from "../shell/amounts";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";

export type Store = Wire["Store"];

/** How long what a store holds lasts, and the shape drawn before it. */
export interface Lasts { text: string; shape: "full" | "empty" | "falling" | "rising" }

/** What the page writes for a store's rate: how its amount moves, and what carts take of it a load at a time. */
export const rateOf = (s: Store): number => s.now!.rate + s.carted;

/** Any rate of a store, with its sign (shell/amounts.ts rounds it). Each is rounded by itself, so a list need not add up. */
export function writeRate(rate: number): string {
  const n = itemsRate(rate * 3600);
  return `${n === "0" ? "" : rate > 0 ? "+" : "\u2212"}${n}`;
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

/** A store that was past its room has come down to it since the view was sent, and what moves it may be more than what took it there. */
const backInRoom = ({ at, stores }: View, now: number): boolean => stores.some(({ cap, now: n }) =>
  cap !== null && n !== null && n.rate < 0 && heldAt(n, at) > cap && heldAt(n, now) <= cap);

/** A store has filled, run out or come back to its room since the view was sent, the camp or a skill has come to a level, or what the countdown counts to has come, so what the view says may have changed. */
export const turned = (view: View, now: number): boolean =>
  view.stores.some((s) => [s.fills_at, s.empties_at].some((t) => t !== null && t > view.at && t <= now)) || backInRoom(view, now) || levelled(view, now) || learned(view, now)
  || view.coming !== null && view.coming.at > view.at && view.coming.at <= now;
