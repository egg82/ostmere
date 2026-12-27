// "Add to Next" on a card's row: each press puts one more of it in the list under Next (SC23). With some in it the button says how
// many are.
import { el, setText, tapFeedback } from "../../ui/dom";
import type { Wire } from "../../api/reset";
import type { ScreenContext, View } from "../shell/screen";
import { wishes } from "../shell/turn/wishes";
import { Doing } from "../work/doing";
import { handsOn, onlyShares } from "../work/facts";
import { inNext } from "../work/run";

/** The server says what Next takes. It takes what can start, what waits for stores or the hands, and what the hands are on. */
const offered = (card: Wire["Card"], view: View): boolean =>
  card.in_next > 0 || card.may_queue || card.queue_as !== null && (handsOn(view, card) || canStart(card));

/** Nothing keeps it: a tap starts it, or it is a line of the mix. */
const canStart = (card: Wire["Card"]): boolean => card.blocked === null && !onlyShares(card) && (card.queue_as === "run" || card.one_tap !== null);

/** `button` stands beside the card's head and `said` under it. */
export function queueWay(ctx: ScreenContext): { button: HTMLElement; said: HTMLElement; draw(card: Wire["Card"], view: View): void } {
  const button = el("button", "quiet-button card-queue");
  button.type = "button";
  button.hidden = true;
  let id = "";
  const doing = new Doing(ctx, () => { button.setAttribute("aria-busy", String(doing.busy)); });
  const wish = wishes(ctx.actions, doing);
  button.addEventListener("click", () => {
    tapFeedback();
    const pressed = id;
    wish((view) => {
      const card = view.cards.find((c) => c.card === pressed);
      return card ? inNext(view, card) : null;
    });
  });
  return {
    button,
    said: doing.said,
    draw: (card, view) => {
      id = card.card;
      doing.draw(view);
      button.hidden = !offered(card, view);
      if (button.hidden) return;
      const words = card.in_next > 0 ? ctx.word("queue_place", { n: String(card.in_next) }) : ctx.word("when_ready");
      setText(button, words);
      button.setAttribute("aria-label", `${words}: ${card.name}`);
    },
  };
}
