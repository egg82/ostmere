// The line that fills while a card is under way. It fills by itself between views, and is begun again only for another job.
import { el } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { type Card, endsOf, runOf } from "./facts";

/** How much of it is filled. A round of the mix goes at its share's pace, so its seconds left aren't its work left. */
function doneOf(card: Card, view: View, ends: number, left: number): number {
  if (card.done_work === null || runOf(view, card)) return Math.max(0, 1 - left / card.work);
  return 1 - (1 - card.done_work / card.work) * left / Math.max(1, ends - view.at);
}

export function timeBar(ctx: ScreenContext): { node: HTMLElement; draw(card: Card, view: View): void } {
  const node = el("div", "card-bar");
  node.setAttribute("aria-hidden", "true");
  node.hidden = true;
  let until: number | null = null;
  return {
    node,
    draw: (card, view) => {
      const ends = endsOf(view, card);
      node.hidden = ends === null || card.work === 0;
      if (ends === null || node.hidden) { until = null; return; }
      const left = Math.max(0, ends - ctx.now()), done = String(doneOf(card, view, ends, left));
      node.style.setProperty("--done", done);   // the still form, for reduced motion
      if (until === ends) return;
      until = ends;
      const fill = el("span", "card-fill");
      fill.style.setProperty("--from", done);
      fill.style.setProperty("--left", `${left}s`);
      node.replaceChildren(fill);
    },
  };
}
