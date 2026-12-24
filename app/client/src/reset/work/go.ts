// Start on a card's row in the opening, where Start is all there is to do with the card: one tap, without opening it.
import { el, setText, tapFeedback } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "./doing";
import { type Card, held, mixOn, runOf } from "./facts";
import { runOnce } from "./run";

/** `button` stands beside the card's head and `said` under it. `open`: the card is open, and has its own.
 *  `started` is told of a tap on it. */
export function startWay(ctx: ScreenContext, started: (card: string) => void): { button: HTMLElement; said: HTMLElement; draw(card: Card, view: View, open: boolean): void } {
  const button = el("button", "main-button card-go");
  button.type = "button";
  button.hidden = true;
  let shown: { card: Card; view: View } | null = null;
  const show = (): void => {
    button.setAttribute("aria-busy", String(doing.busy));
    if (!shown) return;
    const words = ctx.word(doing.unanswered ? "try_again" : "start");
    setText(button, words);
    button.setAttribute("aria-label", `${words}: ${shown.card.name}`);
  };
  const doing = new Doing(ctx, show);
  button.addEventListener("click", () => {
    if (!shown || button.getAttribute("aria-disabled") === "true") return;
    tapFeedback();
    started(shown.card.card);
    const run = runOnce(shown.view, shown.card);
    if (run) void doing.ask(run, { card: shown.card.card, put: "now" });
    else void doing.ask({ kind: "send", card: shown.card.card, person_ids: [] });
  });
  return {
    button,
    said: doing.said,
    draw: (card, view, open) => {
      shown = { card, view };
      doing.draw(view);
      const later = held(view, card) && card.opens_at === null;   // else "When ready" stands here
      const could = card.blocked === null && (card.one_tap === "start" || runOnce(view, card) !== null);
      const next = view.queued.some((q, n) => q.kind !== "mix" && q.card === card.card && n !== view.queued_on);   // its row says "in Next" in Start's place
      button.setAttribute("aria-disabled", String(later));
      button.hidden = view.opened === null || open || next || !(could || later) || card.settings.length > 0 || card.most > 0 || runOf(view, card) !== null || mixOn(card);
      show();
    },
  };
}
