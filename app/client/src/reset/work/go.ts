// A tap on a card's tile (SC23): it starts the card, opens what the card asks first, or marks what is short, as today.
import { tapFeedback } from "../../ui/dom";
import type { Action } from "../shell/actions";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "./doing";
import { type Card, going, held, shortBy } from "./facts";
import { runOnce } from "./run";

/** Who goes, or a setting, comes before the start. */
const asksFirst = (card: Card): boolean => card.settings.length > 0 || card.most > 0;

function startOf(view: View, card: Card): Action | null {
  if (card.blocked !== null || asksFirst(card)) return null;
  if (view.queued.some((q, n) => q.kind !== "mix" && q.card === card.card && n !== view.queued_on)) return null;
  return runOnce(view, card) ?? (card.one_tap === "start" ? { kind: "send", card: card.card, person_ids: [] } : null);
}

const stuck = (view: View, card: Card): boolean =>
  card.blocked !== null || card.unmet_need !== null || going(view, card) || card.price.some((p) => shortBy(p) > 0);

/** Whether a tap does something. */
export const canTap = (view: View, card: Card): boolean => startOf(view, card) !== null || (asksFirst(card) && card.blocked === null) || !stuck(view, card);

/** A phone held upright, where a card is a row (css/work.css has the same query). */
export const isRow = (): boolean => window.matchMedia?.("(max-width: 63.99rem) and (orientation: portrait)").matches ?? false;

/** In the opening the hands are free again in seconds: a tap that comes a moment early puts nothing in front of the player. */
const early = (view: View, card: Card): boolean => view.opened !== null
  && (held(view, card) || (going(view, card) && card.unmet_need === null && !card.price.some((p) => shortBy(p) > 0) && !card.blocked?.unmet.length));

/** `open` shows what is asked first, or all of it on a row that can't start; `started` is told of a tap that starts it. */
export function tileTap(ctx: ScreenContext, node: HTMLElement, tap: HTMLElement, does: { open(): void; started(card: string): void }): { said: HTMLElement; draw(card: Card, view: View): void } {
  let shown: { card: Card; view: View } | null = null;
  const doing = new Doing(ctx, () => { tap.setAttribute("aria-busy", String(doing.busy)); });
  tap.addEventListener("click", () => {
    if (!shown) return;
    const { card, view } = shown;
    const start = startOf(view, card);
    if (start) {
      tapFeedback();
      does.started(card.card);
      void doing.ask(start);
    } else if (canTap(view, card) || (isRow() && !early(view, card))) does.open();
    else fail(node);
  });
  tap.addEventListener("pointerdown", () => { node.classList.add("pressed"); });
  for (const type of ["pointerup", "pointercancel", "pointerleave"]) tap.addEventListener(type, () => { node.classList.remove("pressed"); });
  return { said: doing.said, draw: (card, view) => { shown = { card, view }; doing.draw(view); } };
}

/** Today's mark on a tap that can't be: the tile and what is short on it. */
function fail(node: HTMLElement): void {
  const marked: [Element, string][] = [[node, "tap-failed"], ...Array.from(node.querySelectorAll(".card-need.short"), (n): [Element, string] => [n, "fail-mark"])];
  for (const [n, name] of marked) n.classList.remove(name);
  void node.offsetWidth;   // begins the animation again
  for (const [n, name] of marked) n.classList.add(name);
}
