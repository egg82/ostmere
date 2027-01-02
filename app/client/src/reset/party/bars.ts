// A walker's bar: how much is on it, and what the walk would add. On the party board it stands under the name; the card that shows them
// has them in a list.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import type { Part } from "../work/parts";

export function walkersBar(ctx: ScreenContext, { percent, adds }: Wire["Bar"]): HTMLElement {
  const node = el("span", "walkers-bar"), track = el("span", "walkers-track");
  track.style.setProperty("--full", String(percent / 100));
  track.style.setProperty("--then", String(Math.min(100, percent + adds) / 100));
  track.setAttribute("aria-hidden", "true");
  node.append(track, el("b", "walkers-now", ctx.word("odds", { p: String(percent) })), ...(adds > 0 ? [" ", el("span", "walkers-adds", `+${ctx.word("odds", { p: String(adds) })}`)] : []));
  return node;
}

export function barsPart(ctx: ScreenContext): Part {
  const node = el("ul", "walkers-bars");
  return {
    node,
    draw: ({ card }) => {
      node.hidden = card.bars.length === 0;
      node.replaceChildren(...card.bars.map((b) => {
        const row = el("li", "walkers-row");
        row.append(el("span", "person-name", b.name), " ", walkersBar(ctx, b));
        return row;
      }));
    },
  };
}
