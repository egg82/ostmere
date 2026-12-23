// Where the player lands after a question: what the answer just given was and took, or that the question has gone, until dismissed.
import { el } from "../../ui/dom";
import { itemsNeeded } from "../shell/amounts";
import type { ScreenContext } from "../shell/screen";
import { takes } from "./says";

function dismissable(ctx: ScreenContext, said: HTMLElement, dismissed: () => void): HTMLElement {
  const node = el("div", "given");
  said.setAttribute("role", "status");
  const off = el("button", "quiet-button", ctx.word("dismiss"));
  off.type = "button";
  off.addEventListener("click", () => { dismissed(); node.remove(); });
  node.append(said, off);
  return node;
}

/** The question that has gone, and what the last answer took: none when there is nothing to say. */
export function givenNode(ctx: ScreenContext): HTMLElement[] {
  const out: HTMLElement[] = [];
  if (ctx.asking.gone) {
    const said = el("div");
    said.append(el("p", "", ctx.word("ask_gone")));
    out.push(dismissable(ctx, said, () => { ctx.asking.gone = false; }));
  }
  const a = ctx.asking.given;
  if (!a) return out;
  const said = el("div");
  said.append(el("p", "", ctx.word("answered", { answer: a.button })));
  for (const p of a.cost) said.append(el("p", "", ctx.word("spent", { n: itemsNeeded(p.need_units), item: p.name })));
  for (const work of takes({ ...a, cost: [] })) said.append(el("p", "", `${ctx.word("answer_cost")} ${work}`));
  out.push(dismissable(ctx, said, () => { ctx.asking.given = null; }));
  return out;
}
