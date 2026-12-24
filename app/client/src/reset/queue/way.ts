// "When ready" on a card's row: puts it at the queue's end, while Card.opens_at says when it could be tapped. Once in, it says so and stays where it was.
import { el, setText, tapFeedback } from "../../ui/dom";
import type { Wire } from "../../api/reset";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "../work/doing";
import { made, type Meant } from "../shell/turn/meant";

/** `button` stands beside the card's head and `said` under it. */
export function queueWay(ctx: ScreenContext): { button: HTMLElement; said: HTMLElement; draw(card: Wire["Card"], view: View): void } {
  const button = el("button", "quiet-button card-queue");
  button.type = "button";
  button.hidden = true;
  let shown: { card: Wire["Card"]; view: View } | null = null;
  const doing = new Doing(ctx, () => { button.setAttribute("aria-busy", String(doing.busy)); });
  button.addEventListener("click", () => {
    if (!shown || button.getAttribute("aria-disabled") === "true") return;
    const meant: Meant = { card: shown.card.card, put: "last" };
    const action = made(shown.view, meant);
    if (action === null) return;
    tapFeedback();
    void doing.ask(action, meant);
  });
  return {
    button,
    said: doing.said,
    draw: (card, view) => {
      shown = { card, view };
      doing.draw(view);
      const queued = view.queued.some((q, n) => q.kind !== "mix" && q.card === card.card && n !== view.queued_on);
      button.hidden = !queued && (card.queue_as !== "tap" || card.opens_at === null);
      if (button.hidden) return;
      const words = ctx.word(queued ? "queued" : "when_ready");
      setText(button, words);
      button.setAttribute("aria-label", `${words}: ${card.name}`);
      button.setAttribute("aria-disabled", String(queued));
    },
  };
}
