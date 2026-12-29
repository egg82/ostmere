// Taking back an order of somebody else's job, in Next's own word (1128): only while the order stands, so before anything of it has begun.
import { el, setText } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import { Doing } from "../doing";
import type { Part } from "../parts";

export function takeBackPart(ctx: ScreenContext): Part {
  const node = el("section", "card-start"), button = el("button", "quiet-button");
  let card = "", stands = false;
  const show = (): void => {
    if (doing.busy) button.setAttribute("aria-busy", "true");
    else button.removeAttribute("aria-busy");
    setText(button, ctx.word(doing.unanswered ? "try_again" : "queue_out"));
    button.hidden = !stands;
    node.hidden = !stands && doing.said.textContent === "";
  };
  const doing = new Doing(ctx, show);
  button.type = "button";
  button.addEventListener("click", () => { void doing.ask({ kind: "order_job", card, stands: false }); });
  node.append(button, doing.said);
  return {
    node,
    said: doing.said,
    draw: (drawn) => {
      card = drawn.card.card;
      stands = drawn.card.job_order === "stands";
      doing.draw(drawn.view);
      show();
    },
  };
}
