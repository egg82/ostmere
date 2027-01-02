// Starting and stopping a card that nobody has to be picked for, and why it wasn't done, at the card. A button whose tap would be
// refused says why instead: it can still be reached and read, and sends nothing.
import { el, setText } from "../../ui/dom";
import { blockedLines, reasons } from "../shell/refusal";
import type { Action } from "../shell/actions";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "./doing";
import { everyDay } from "./every/day";
import { type Card, handsOn, held, inHand, onlyShares, toldAbove } from "./facts";
import { forLater, handsBusy, oneMore, runOnce, tapInNext, waits } from "./run";
import { wishes } from "../shell/turn/wishes";
import type { Part } from "./parts";
import { sounds } from "../sound/press";

/** Why a tap does nothing: a full store by the tile's own word, the job that has the hands by its name, else what the server says. Nothing
 *  while other work has the hands and it goes in Next or stands there, which its row says. */
function keptFrom(ctx: ScreenContext, view: View, card: Card): string[] | null {
  if (!card.blocked || toldAbove(view, card) || tapInNext(view, card) || handsBusy(view, card) && waits(view, card)) return null;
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
  let next = false;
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
      if (tap !== null) setText(button, ctx.word(doing.unanswered ? "try_again" : next ? "when_ready" : tap));
    }
  };
  const doing = new Doing(ctx, show, () => why ?? []);
  const wish = wishes(ctx.actions, doing);
  button.type = "button";
  node.append(button, doing.said);
  button.addEventListener("click", () => {
    if (why !== null) return;
    const pressed = card, send: Action = { kind: "send", card: pressed, person_ids: [] };
    if (run === null) { void doing.ask(send); return; }
    const listed = next;
    wish((view) => {
      const now = view.cards.find((c) => c.card === pressed);
      return now ? (listed ? tapInNext(view, now) : null) ?? oneMore(view, now)?.action ?? runOnce(view, now) : null;
    });
  });
  return {
    node,
    said: doing.said,
    draw: (drawn) => {
      card = drawn.card.card;
      const queued = onlyShares(drawn.card) ? null : tapInNext(drawn.view, drawn.card);
      // the button of one that the hands are on is its stop; a tap of its row is what adds one
      run = onlyShares(drawn.card) || handsOn(drawn.view, drawn.card) ? null : queued ?? runOnce(drawn.view, drawn.card);
      tap = onlyShares(drawn.card) ? null : run ? "start" : drawn.card.one_tap;
      next = queued !== null || tap === "start" && !handsOn(drawn.view, drawn.card) && forLater(drawn.view, drawn.card);
      const away = everyDay(drawn.card) && !toldAbove(drawn.view, drawn.card) ? drawn.card.cannot_go : [];
      const kept = keptFrom(ctx, drawn.view, drawn.card);
      why = kept && [...kept, ...reasons(ctx, { blocked: null, cannot_go: away })];
      sounds(button, tap === "start" ? drawn.card.press : null);
      doing.draw();
      show();
    },
  };
}
