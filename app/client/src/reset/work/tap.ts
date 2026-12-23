// Starting and stopping a card that nobody has to be picked for, and why it wasn't done, at the card.
import { el, setText } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import { Doing } from "./doing";
import type { Part } from "./parts";

export function tapPart(ctx: ScreenContext): Part {
  const node = el("section", "card-tap");
  const button = el("button", "main-button");
  let card = "";
  let tap: "start" | "stop" | null = null;
  const show = (): void => {
    if (doing.busy) button.setAttribute("aria-busy", "true");
    else button.removeAttribute("aria-busy");
    button.hidden = tap === null;
    node.hidden = button.hidden && doing.said.textContent === "";
    button.className = tap === "stop" ? "quiet-button" : "main-button";
    if (tap !== null) setText(button, ctx.word(doing.unanswered ? "try_again" : tap));
  };
  const doing = new Doing(ctx, show);
  button.type = "button";
  node.append(button, doing.said);
  button.addEventListener("click", () => { void doing.ask({ kind: "send", card, person_ids: [] }); });
  return {
    node,
    draw: (drawn) => {
      card = drawn.card.card;
      tap = drawn.card.one_tap;
      doing.draw(drawn.view);
      show();
    },
  };
}
