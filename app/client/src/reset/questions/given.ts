// Where the player lands after a question: what the answer just given took, or that the question has gone, until dismissed.
import { el } from "../../ui/dom";
import { goodsList } from "../scene/saying";
import { gains } from "../shell/amounts";
import type { ScreenContext } from "../shell/screen";
import { cross } from "../talk/cross";
import { takes } from "./says";

function dismissable(ctx: ScreenContext, said: HTMLElement, dismissed: () => void): HTMLElement {
  const node = el("div", "given");
  said.setAttribute("role", "status");
  node.append(said, cross(ctx, () => {
    dismissed();
    // its place stays until no finger is near: what is under it would come up under the one that has just tapped
    const wait = ctx.press.wait(ctx.press.now());
    if (wait === 0) { node.remove(); return; }
    node.style.visibility = "hidden";
    window.setTimeout(() => { node.remove(); }, wait);
  }));
  return node;
}

/** What `givenNode` says now: while it is the same, its cross stays where it is. */
export const givenKey = (ctx: ScreenContext): unknown[] => [ctx.asking.gone, ctx.asking.given];

/** The question that has gone, and what the last answer took: none when there is nothing to say. */
export function givenNode(ctx: ScreenContext): HTMLElement[] {
  const out: HTMLElement[] = [];
  if (ctx.asking.gone) {
    const said = el("div");
    said.append(el("p", "", ctx.word("ask_gone")));
    out.push(dismissable(ctx, said, () => { ctx.asking.gone = false; }));
  }
  const a = ctx.asking.given;
  if (!a || takes(a).length === 0) return out;
  const said = el("div");
  if (a.cost.length > 0) said.append(goodsList(ctx, "goods", gains([], a.cost.map((p) => ({ ...p, units: -p.need_units })))));
  for (const work of takes({ ...a, cost: [] })) said.append(el("p", "", work));
  out.push(dismissable(ctx, said, () => { ctx.asking.given = null; }));
  return out;
}
