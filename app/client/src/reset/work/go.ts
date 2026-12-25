// A tap on a card's row (SC23): it starts the card, or opens what the card asks first.
import { tapFeedback } from "../../ui/dom";
import type { Action } from "../shell/actions";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "./doing";
import { type Card, going, handsOn, shortBy } from "./facts";
import { runOnce } from "./run";

/** Who goes, or a setting, comes before the start. */
const asksFirst = (card: Card): boolean => card.settings.length > 0 || card.most > 0;

/** It waits its turn in Next, where a tap would add no second. */
const waits = (view: View, card: Card): boolean => view.queued.some((q, n) => q.kind !== "mix" && q.card === card.card && n !== view.queued_on);

function startOf(view: View, card: Card): Action | null {
  // taking up what was left asks nothing again: its settings were read as the stage started
  if (card.blocked !== null || asksFirst(card) && !card.nobody_on) return null;
  return runOnce(view, card) ?? (card.one_tap === "start" ? { kind: "send", card: card.card, person_ids: [] } : null);
}

const stuck = (view: View, card: Card): boolean =>
  card.blocked !== null || card.unmet_need !== null || going(view, card) || card.price.some((p) => shortBy(p) > 0);

/** Whether the card is one button: a tap starts it, or opens what it asks first. A job the mix is doing is one too, where a tap takes
 *  the hands to it; the job the hands are on is not. */
export const canTap = (view: View, card: Card): boolean => !handsOn(view, card) && !waits(view, card) && (startOf(view, card) !== null || !stuck(view, card));

/** `open` shows what is asked first; `started` is told of a tap that starts it. A card that is no button keeps its node, out of the
 *  tab order, so the focus stays through the change. */
export function tileTap(ctx: ScreenContext, node: HTMLElement, tap: HTMLElement, does: { open(): void; started(card: string): void }): { said: HTMLElement; draw(card: Card, view: View): void } {
  let shown: { card: Card; view: View } | null = null;
  const doing = new Doing(ctx, () => { tap.setAttribute("aria-busy", String(doing.busy)); });
  tap.addEventListener("click", () => {
    if (!shown || !canTap(shown.view, shown.card)) return;
    const { card, view } = shown;
    const start = startOf(view, card);
    if (!start) { does.open(); return; }
    tapFeedback();
    does.started(card.card);
    void doing.ask(start);
  });
  tap.addEventListener("pointerdown", () => { node.classList.add("pressed"); });
  for (const type of ["pointerup", "pointercancel", "pointerleave"]) tap.addEventListener(type, () => { node.classList.remove("pressed"); });
  return {
    said: doing.said,
    draw: (card, view) => {
      shown = { card, view };
      doing.draw(view);
      const is = canTap(view, card);
      if (is) tap.removeAttribute("role"); else tap.setAttribute("role", "group");
      tap.setAttribute("tabindex", is ? "0" : "-1");
      tap.setAttribute("aria-disabled", String(!is));
    },
  };
}
