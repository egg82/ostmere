// Starting and stopping a card that nobody has to be picked for, and why it wasn't done, at the card. A button whose tap would be
// refused says why instead: it can still be reached and read, and sends nothing.
import { el, setText } from "../../ui/dom";
import { blockedLines } from "../shell/refusal";
import type { Action } from "../shell/actions";
import type { ScreenContext } from "../shell/screen";
import { Doing } from "./doing";
import { runOnce } from "./run";
import type { Part } from "./parts";

export function tapPart(ctx: ScreenContext): Part {
  const node = el("section", "card-tap");
  const button = el("button", "main-button");
  let card = "";
  let tap: "start" | "stop" | null = null;
  let why: string[] | null = null;
  let run: Action | null = null;
  const show = (): void => {
    if (doing.busy) button.setAttribute("aria-busy", "true");
    else button.removeAttribute("aria-busy");
    button.hidden = tap === null && why === null;
    node.hidden = button.hidden && doing.said.textContent === "";
    button.className = tap === "stop" ? "quiet-button" : "main-button";
    if (why !== null) {
      button.setAttribute("aria-disabled", "true");
      button.replaceChildren(...why.flatMap((line) => [el("span", "tap-why", line), " "]).slice(0, -1));
    } else {
      button.removeAttribute("aria-disabled");
      if (tap !== null) setText(button, ctx.word(doing.unanswered ? "try_again" : tap));
    }
  };
  const doing = new Doing(ctx, show, () => why ?? []);
  button.type = "button";
  node.append(button, doing.said);
  button.addEventListener("click", () => {
    if (why !== null) return;
    if (run) void doing.ask(run, { card, put: "now" });
    else void doing.ask({ kind: "send", card, person_ids: [] });
  });
  return {
    node,
    said: doing.said,
    draw: (drawn) => {
      card = drawn.card.card;
      run = runOnce(drawn.view, drawn.card);
      tap = run ? "start" : drawn.card.one_tap;
      why = drawn.card.blocked && blockedLines(ctx, drawn.card.blocked);
      doing.draw(drawn.view);
      show();
    },
  };
}
