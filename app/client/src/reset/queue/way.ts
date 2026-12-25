// "When ready" on a card's row: puts it at the queue's end, while Card.opens_at says when it could be tapped. Once in, the button says
// its place in Next, and a second press takes the card out.
import { el, setText, tapFeedback } from "../../ui/dom";
import type { Wire } from "../../api/reset";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "../work/doing";
import { underWay } from "../work/facts";
import { entryOf, setQueue, withCard } from "./entries";

/** `button` stands beside the card's head and `said` under it. */
export function queueWay(ctx: ScreenContext): { button: HTMLElement; said: HTMLElement; draw(card: Wire["Card"], view: View): void } {
  const button = el("button", "quiet-button card-queue");
  button.type = "button";
  button.hidden = true;
  let shown: { card: Wire["Card"]; view: View } | null = null;
  const doing = new Doing(ctx, () => { button.setAttribute("aria-busy", String(doing.busy)); });
  const mine = (view: View, card: Wire["Card"], n: number): boolean => {
    const q = view.queued[n]!;
    return q.kind !== "mix" && q.card === card.card && n !== view.queued_on;
  };
  button.addEventListener("click", () => {
    if (!shown) return;
    const { view, card } = shown;
    const action = button.getAttribute("aria-pressed") === "true"
      ? setQueue(view.queued.filter((_, n) => !mine(view, card, n)).map(entryOf))
      : withCard(view, card, !card.nobody_on && underWay(view, card));   // one left alone is taken up where it stands
    if (action === null) return;
    tapFeedback();
    void doing.ask(action);
  });
  return {
    button,
    said: doing.said,
    draw: (card, view) => {
      shown = { card, view };
      doing.draw(view);
      const first = view.queued.findIndex((_, n) => mine(view, card, n)), queued = first >= 0;
      button.hidden = !queued && (card.queue_as === null || card.opens_at === null);
      if (button.hidden) return;
      // its place among those waiting: what the hands are on is not one of them
      const at = first + (view.queued_on !== null && view.queued_on < first ? 0 : 1);
      const words = queued ? `${ctx.word("heading/queue")} ${at}` : ctx.word("when_ready");
      setText(button, words);
      button.setAttribute("aria-label", queued ? `${words}: ${card.name}. ${ctx.word("queue_out")}` : `${words}: ${card.name}`);
      button.setAttribute("aria-pressed", String(queued));
    },
  };
}
