// What the answer just given was and took, where the player lands after it, until it is dismissed.
import { el } from "../../ui/dom";
import { itemsNeeded } from "../shell/amounts";
import type { ScreenContext } from "../shell/screen";
import { takes } from "./says";

/** One node, or none when there is nothing to say. */
export function givenNode(ctx: ScreenContext): HTMLElement[] {
  const a = ctx.asking.given;
  if (!a) return [];
  const node = el("div", "given");
  const said = el("div");
  said.setAttribute("role", "status");
  said.append(el("p", "", ctx.word("answered", { answer: a.button })));
  for (const p of a.cost) said.append(el("p", "", ctx.word("spent", { n: itemsNeeded(p.need_units), item: p.name })));
  for (const work of takes({ ...a, cost: [] })) said.append(el("p", "", `${ctx.word("answer_cost")} ${work}`));
  const off = el("button", "quiet-button", ctx.word("dismiss"));
  off.type = "button";
  off.addEventListener("click", () => { ctx.asking.given = null; node.remove(); });
  node.append(said, off);
  return [node];
}
