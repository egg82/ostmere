// Starting and stopping a card that nobody has to be picked for, and why it wasn't done, at the card.
import { el, setText } from "../../ui/dom";
import { whyNot } from "../shell/refusal";
import type { ScreenContext, View } from "../shell/screen";
import type { Part } from "./parts";

export function tapPart(ctx: ScreenContext): Part {
  const node = el("section", "card-tap");
  const button = el("button", "main-button");
  const refused = el("p", "refused");
  let card = "";
  let tap: "start" | "stop" | null = null;
  let view: View | null = null;
  /** The view on screen when no answer came; the next view says how things stand. */
  let unanswered: View | null = null;
  button.type = "button";
  refused.setAttribute("role", "status");
  node.append(button, refused);
  button.addEventListener("click", () => { void send(); });

  const label = (): void => { if (tap !== null) setText(button, ctx.word(unanswered ? "try_again" : tap)); };

  async function send(): Promise<void> {
    if (button.getAttribute("aria-busy")) return;
    button.setAttribute("aria-busy", "true");
    refused.textContent = "";
    unanswered = null;
    try {
      const got = await ctx.actions.act({ kind: "send", card, person_ids: [] });
      if (got) { refused.textContent = whyNot(ctx, got); node.hidden = false; }
    } catch {
      unanswered = view;
      refused.textContent = ctx.word("no_answer");
    } finally {
      button.removeAttribute("aria-busy");
      label();
    }
  }
  return {
    node,
    draw: (drawn) => {
      const now = drawn.card;
      card = now.card;
      tap = now.one_tap;
      view = drawn.view;
      if (unanswered && unanswered !== view) { unanswered = null; refused.textContent = ""; }
      button.hidden = tap === null;
      node.hidden = button.hidden && refused.textContent === "";
      button.className = tap === "stop" ? "quiet-button" : "main-button";
      label();
    },
  };
}
