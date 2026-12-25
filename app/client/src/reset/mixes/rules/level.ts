// A rule's two levels as parts of what its store can hold (SC75), in basis points, as the server keeps them.
import type { View } from "../../shell/screen";
import { itemsSet } from "../../shell/amounts";
import { STEP, WHOLE } from "../shares";
import type { Mark, StoreRule } from "./ruleset";

/** What the store can hold, in engine units. Null: it has no limit, or it isn't on screen. */
export type Cap = number | null;
export interface Pair { share: number; until_share: number }

// A store that isn't there or holds nothing has no percent.
export const capOf = (view: View, store: string): Cap => view.stores.find((s) => s.store === store)?.cap || null;

/** The rule's levels as shares. An amount is read against today's limit, and as full past it. Null: there is none to read it against. */
export function sharesOf(when: StoreRule, cap: Cap): Pair | null {
  const part = (mark: Mark): number | null => {
    if (mark.kind === "share") return mark.share;
    return cap === null ? null : Math.min(WHOLE, (mark.units / cap) * WHOLE);
  };
  const share = part(when.comes_on), until = part(when.lets_go);
  return share === null || until === null ? null : { share, until_share: until };
}

/** The two marks of a pair, as they are sent. */
export const marksOf = (pair: Pair): Pick<StoreRule, "comes_on" | "lets_go"> => ({ comes_on: { kind: "share", share: pair.share }, lets_go: { kind: "share", share: pair.until_share } });

/** What a share comes to in items, or nothing where the limit isn't known. */
export const amountText = (share: number, cap: Cap): string => (cap === null ? "" : `(${itemsSet(Math.round((share * cap) / WHOLE))})`);

/** The next step up or down from a share, or null at the end. */
export function levelStep(share: number, way: 1 | -1): number | null {
  if (way > 0 ? share >= WHOLE : share <= 0) return null;
  return Math.min(WHOLE, way > 0 ? (Math.floor(share / STEP) + 1) * STEP : (Math.ceil(share / STEP) - 1) * STEP);
}

/** The pair with one level set. Where it lets go is never on the wrong side of where it starts: the other follows. */
export function withLevel(pair: Pair, over: boolean, which: keyof Pair, to: number): Pair {
  const whole = (share: number): number => Math.min(WHOLE, Math.round(share));
  const next = { share: whole(pair.share), until_share: whole(pair.until_share), [which]: to };
  const crossed = over ? next.until_share > next.share : next.until_share < next.share;
  return crossed ? { share: to, until_share: to } : next;
}

/** Where a new rule starts, as today's do (game/condition/storerule.ts, defaultRule): under a quarter until three quarters, or full until half. */
export const firstLevels = (over: boolean): Pair => (over ? { share: WHOLE, until_share: 5000 } : { share: 2500, until_share: 7500 });
