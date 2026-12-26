// Starting and stopping a card that nobody has to be picked for, and why it wasn't done, at the card. A button whose tap would be
// refused says why instead: it can still be reached and read, and sends nothing.
import { el, setText } from "../../ui/dom";
import { blockedLines, reasons } from "../shell/refusal";
import type { Action } from "../shell/actions";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "./doing";
import { everyDay } from "./every/day";
import { type Card, held, inHand, onlyShares } from "./facts";
import { runOnce } from "./run";
import type { Part } from "./parts";

/** Why a tap starts nothing: a full store by the tile's own word, the job that has the hands by its name, else what the server says. */
function keptFrom(ctx: ScreenContext, view: View, card: Card): string[] | null {
  if (!card.blocked) return null;
  const busy = held(view, card) ? inHand(view) : undefined;
  const reason = card.no_room ? ctx.word("full") : busy ? ctx.word("hands_busy", { card: busy.name }) : card.blocked.reason;
  return blockedLines(ctx, { ...card.blocked, reason });
}

export function tapPart(ctx: ScreenContext): Part {
  const node = el("section", "card-start");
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
  button.addEventListener("click", () => { if (why === null) void doing.ask(run ?? { kind: "send", card, person_ids: [] }); });
  return {
    node,
    said: doing.said,
    draw: (drawn) => {
      card = drawn.card.card;
      run = onlyShares(drawn.card) ? null : runOnce(drawn.view, drawn.card);
      tap = onlyShares(drawn.card) ? null : run ? "start" : drawn.card.one_tap;
      const away = everyDay(drawn.card) ? drawn.card.cannot_go : [];
      const kept = keptFrom(ctx, drawn.view, drawn.card);
      why = kept && [...kept, ...reasons(ctx, { blocked: null, cannot_go: away })];
      doing.draw(drawn.view);
      show();
    },
  };
}
