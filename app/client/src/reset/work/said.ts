// What finished jobs of the opening said, at the top of the work page.
import { el } from "../../ui/dom";
import { saidNodes } from "../party/ended";
import type { ScreenContext, View } from "../shell/screen";

/** Null: there is nothing to say. Drawn only when it says something else, so that it is read out once. */
export function saidList(ctx: ScreenContext): { node: HTMLElement; draw(view: View | null): void } {
  const node = el("div", "work-said");
  node.setAttribute("role", "status");
  let saying = "";
  return {
    node,
    draw: (view) => {
      const nodes = view ? saidNodes(ctx, view) : [], now = view ? JSON.stringify(view.ended) : "";
      node.hidden = nodes.length === 0;
      if (now === saying) return;
      saying = now;
      node.replaceChildren(...nodes);
    },
  };
}
