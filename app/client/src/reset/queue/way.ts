// "Add to Next" on a card's row, a plus in a narrow cell: each press puts one more of the job in the list under Next (SC23). With some
// in it the count stands under the plus. A screen reader and the tip on hover have it in words. On somebody else's job it orders the job
// from them, once: the order that stands is its count (1125). A party that waits for the player to come home is ordered the same way, and
// `pick` opens its board where somebody has to be picked first (1130).
import { el, setText, tapFeedback } from "../../ui/dom";
import type { Wire } from "../../api/reset";
import type { ScreenContext, View } from "../shell/screen";
import { wishes } from "../shell/turn/wishes";
import { Doing } from "../work/doing";
import { byLoad, handsOn, onlyShares } from "../work/facts";
import { inNext } from "../work/run";
import { waitingIn } from "./entries";
import { sounds } from "../sound/press";

/** The server says what Next takes. It takes what can start, what waits for stores or the hands, and what the hands are on. */
const offered = (card: Wire["Card"], view: View): boolean =>
  card.job_order !== null || card.in_next > 0 || card.may_queue || card.queue_as !== null && !byLoad(card) && (handsOn(view, card) || canStart(card));

/** Nothing keeps it: a tap starts it, or it is a line of the mix. */
const canStart = (card: Wire["Card"]): boolean => card.blocked === null && !onlyShares(card) && (card.queue_as === "run" || card.one_tap !== null);

/** `button` stands beside the card's head and `said` under it. */
export function queueWay(ctx: ScreenContext, pick: () => void): { button: HTMLElement; said: HTMLElement; draw(card: Wire["Card"], view: View): void } {
  const button = el("button", "quiet-button card-queue");
  button.type = "button";
  button.hidden = true;
  let id = "", order: Wire["Card"]["job_order"] = null;
  const doing = new Doing(ctx, () => { button.setAttribute("aria-busy", String(doing.busy)); });
  const wish = wishes(ctx.actions, doing);
  button.addEventListener("click", () => {
    tapFeedback();
    const pressed = id;
    if (order === "pick") { pick(); return; }
    wish((view) => {
      const card = view.cards.find((c) => c.card === pressed);
      if (card && card.job_order !== null) return card.job_order === "open" ? { kind: "order_job", card: pressed, stands: true } : null;
      return card ? inNext(view, card) : null;
    });
  });
  return {
    button,
    said: doing.said,
    draw: (card, view) => {
      id = card.card;
      order = card.job_order;
      sounds(button, card.press);
      doing.draw(view);
      button.hidden = !offered(card, view);
      if (button.hidden) return;
      const ordered = card.job_order === "stands", waits = ordered ? 1 : waitingIn(view, card.card);
      const words = ordered ? ctx.word("heading/waiting_part") : card.job_order !== null && card.most === 0 ? ctx.word("start") : waits > 0 ? ctx.word("queue_place", { n: String(waits) }) : ctx.word("when_ready");
      if (ordered) button.setAttribute("aria-disabled", "true");
      else button.removeAttribute("aria-disabled");
      setText(button, waits > 0 ? String(waits) : "");
      button.setAttribute("title", words);
      button.setAttribute("aria-label", `${words}: ${card.name}`);
    },
  };
}
