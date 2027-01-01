// A store that a job or an answer moves: what there is now and what there will be after, each number once (SC17, SC23).
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import { around, change } from "../mixes/editor/does";
import { heldAt, itemsHeld, itemsNeeded, itemsStored } from "../shell/amounts";
import type { ScreenContext, View } from "../shell/screen";
import { type Card, handsOn, shortBy } from "../work/facts";

type Store = View["stores"][number];
const GAP = "\u0001";

export const storeOf = (view: View, id: string): Store | undefined => view.stores.find((s) => s.store === id);

/** The job's pile holds the whole price. */
export const allLaid = (p: Wire["Price"]): boolean => p.need_units > 0 && p.laid_units >= p.need_units;

/** All of it lies by the job, so the store gives nothing more: a tick, which is heard as "5 / 5". */
function laidBy(ctx: ScreenContext, p: Wire["Price"]): HTMLElement {
  const n = itemsNeeded(p.need_units), node = el("b", "need-have"), tick = el("span", "", "\u2713");
  tick.setAttribute("aria-hidden", "true");
  node.append(tick, el("span", "heard-only", ctx.word("amount", { n, cap: n })));
  return node;
}

/** "11 → 8", or "4" where a part of a piece leaves the whole count as it was. What there is of what is asked, "5 / 12", where that is short. */
export function taken(ctx: ScreenContext, view: View, p: Wire["Price"]): HTMLElement {
  if (p.have_units === null) return el("b", "need-have", itemsNeeded(p.need_units));
  if (allLaid(p)) return laidBy(ctx, p);
  const store = storeOf(view, p.store), there = store?.now ? heldAt(store.now, ctx.now()) : p.have_units - p.laid_units;
  const was = itemsStored(store, there), then = itemsStored(store, Math.max(0, there - (p.need_units - p.laid_units)));
  if (shortBy(p) > 0) return el("b", "need-have", ctx.word("amount", { n: itemsHeld(Math.min(p.have_units, p.need_units)), cap: itemsNeeded(p.need_units) }));
  return change(ctx, was, then);
}

/** "2 → 4 / 12", the last its limit. Null: how much comes isn't sure, or nobody has counted what there is. */
export function given(ctx: ScreenContext, view: View, card: Card, made: { store: string; row: Store | undefined }): (Node | string)[] | null {
  const units = card.makes.find((m) => m.store === made.store)?.units, store = made.row;
  if (units === undefined) return null;
  // of a store that the town has never had there is none, and no limit is known
  if (!store) return [change(ctx, itemsStored(undefined, 0), itemsStored(undefined, units))];
  if (!store.now) return null;
  const there = heldAt(store.now, ctx.now());
  // of a round that the hands are on the view has what was left as it was sent
  const from = handsOn(view, card) ? heldAt(store.now, view.at) : there;
  const whole = card.makes_whole.includes(made.store);   // past the room if need be (847)
  const then = whole || store.cap === null ? from + units : Math.max(there, Math.min(store.cap, from + units));
  const moved = change(ctx, itemsStored(store, there), itemsStored(store, then));
  if (store.cap === null) return [moved];
  const figure = el("span", "unbroken");
  figure.append(...around(ctx, "amount", { n: GAP, cap: itemsHeld(store.cap) }, moved));
  return [figure];
}
