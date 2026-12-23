// Starting and stopping a card that nobody has to be picked for, and why it was refused, at the card.
import { el, setText } from "../../ui/dom";
import type { Wire } from "../../api/reset";
import { items } from "../shell/amounts";
import type { ScreenContext } from "../shell/screen";
import type { Part } from "./parts";

export function tapPart(ctx: ScreenContext): Part {
  const node = el("section", "card-tap");
  const button = el("button", "main-button");
  const refused = el("p", "refused");
  let card = "";
  button.type = "button";
  refused.setAttribute("role", "status");
  node.append(button, refused);
  button.addEventListener("click", () => { void send(); });

  async function send(): Promise<void> {
    if (button.getAttribute("aria-busy")) return;
    button.setAttribute("aria-busy", "true");
    refused.textContent = "";
    try {
      const got = await ctx.actions.act({ kind: "send", card, person_ids: [] });
      if (got) { refused.textContent = whyNot(ctx, got); node.hidden = false; }
    } finally {
      button.removeAttribute("aria-busy");
    }
  }
  return {
    node,
    draw: ({ card: now }) => {
      card = now.card;
      button.hidden = now.one_tap === null;
      node.hidden = button.hidden && refused.textContent === "";
      button.className = now.one_tap === "stop" ? "quiet-button" : "main-button";
      if (now.one_tap !== null) setText(button, ctx.word(now.one_tap));
    },
  };
}

/** The written reason, what is short and who can't go. A refusal with none of them came because the card had changed. */
export function whyNot(ctx: ScreenContext, got: Wire["Refused"]): string {
  const said = [
    ...(got.blocked?.reason ? [got.blocked.reason] : []),
    ...(got.blocked?.short ?? []).map((s) => `${ctx.word("short_of", { item: s.name, n: items(s.units) })}.`),
    ...got.cannot_go.map((k) => (k.because === null ? k.name : `${k.name}: ${k.because}`)),
  ];
  return said.length > 0 ? said.join(" ") : ctx.word("changed");
}
