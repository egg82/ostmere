// A tap on a card's row (SC23): one more of it, started or put in Next, or it opens what the card asks first.
import { tapFeedback } from "../../ui/dom";
import { atOnce } from "../shell/turn/expected/hands";
import { wishes } from "../shell/turn/wishes";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "./doing";
import { type Card, going, handsOn, shortBy } from "./facts";
import { inNext, oneMore, startOf } from "./run";
import { sounds } from "../sound/press";

const stuck = (view: View, card: Card): boolean =>
  card.blocked !== null || card.unmet_need !== null || card.cannot_go.length > 0 || going(view, card) || card.price.some((p) => shortBy(p) > 0);

/** Whether a tap starts the card, or opens what it asks first; any other tap only opens it. A job the mix is doing can be started too,
 *  where a tap takes the hands to it; the job the hands are on can't. */
export const canTap = (view: View, card: Card): boolean =>
  !handsOn(view, card) && (card.share_ask || startOf(view, card) !== null || !stuck(view, card));

/** `open` shows the card; `started` is told of a tap that starts it. Each press is one more, asked in its turn and made on the view
 *  there is then: a second one that comes before the first is answered goes where the first left room for it. */
export function tileTap(ctx: ScreenContext, node: HTMLElement, tap: HTMLElement, does: { open(): void; started(card: string): void }): { said: HTMLElement; draw(card: Card, view: View): void } {
  let shown: { card: Card; view: View } | null = null;
  let down = false;
  // what isn't known before the answer (turn/expected) stays pressed till it comes
  const press = (): void => { node.classList.toggle("pressed", down || doing.busy && !!shown && (shown.card.queue_as === null || atOnce(shown.card))); };
  const doing = new Doing(ctx, () => { tap.setAttribute("aria-busy", String(doing.busy)); press(); });
  const wish = wishes(ctx.actions, doing);
  tap.addEventListener("click", () => {
    if (!shown) return;
    const id = shown.card.card, more = oneMore(shown.view, shown.card);
    sounds(tap, more ? shown.card.press : "silent");
    if (!more) { does.open(); return; }
    tapFeedback();
    if (more.starts) does.started(id);
    const now = (view: View): Card | undefined => view.cards.find((c) => c.card === id);
    // a send says one more by itself, so where the newer view makes nothing of the press it goes as pressed, and the answer says why
    const asPressed = more.action.kind === "send" ? more.action : null;
    wish((view) => { const card = now(view); return (card && oneMore(view, card)?.action) ?? asPressed; },
      (view) => { const card = now(view); return card ? inNext(view, card) : null; });
  });
  tap.addEventListener("pointerdown", () => { down = true; press(); });
  for (const type of ["pointerup", "pointercancel", "pointerleave"]) tap.addEventListener(type, () => { down = false; press(); });
  return {
    said: doing.said,
    draw: (card, view) => {
      shown = { card, view };
      doing.draw();
      // a greyed tile says nothing of opening, so that it still sounds refused
      if (oneMore(view, card) || (tap as HTMLButtonElement).disabled) tap.removeAttribute("aria-haspopup");
      else tap.setAttribute("aria-haspopup", "dialog");
    },
  };
}
