// A walker's bar: how much is on it, and what the walk would add. On the party board it stands under the name; the card that shows them
// has them in a list.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import type { Part } from "../work/parts";

/** What is seen of it is hidden from a screen reader, which hears it in words. */
export function walkersBar(ctx: ScreenContext, { person, name, percent, adds }: Wire["Bar"]): HTMLElement {
  const node = el("span", "walkers-bar"), track = el("span", "walkers-track");
  track.style.setProperty("--full", String(percent / 100));
  track.style.setProperty("--then", String(Math.min(100, percent + adds) / 100));
  const seen = [track, el("b", "walkers-now", String(percent)), ...(adds > 0 ? [el("span", "walkers-adds", `+${adds}`)] : [])];
  for (const part of seen) part.setAttribute("aria-hidden", "true");
  const says = person === "player" ? ctx.word("bar_says_you", { n: String(percent) }) : ctx.word("bar_says", { name, n: String(percent) });
  const heard = [says, ...(adds > 0 ? [ctx.word("bar_adds", { n: String(adds) })] : [])];
  node.append(...seen, el("span", "heard-only", heard.join(" ")));
  return node;
}

export function barsPart(ctx: ScreenContext): Part {
  const node = el("ul", "walkers-bars");
  return {
    node,
    draw: ({ card }) => {
      const bars = card.bars ?? [];   // a server of the image before this one sends none
      node.hidden = bars.length === 0;
      node.replaceChildren(...bars.map((b) => {
        const row = el("li", "walkers-row");
        row.append(el("span", "person-name", b.name), " ", walkersBar(ctx, b));
        return row;
      }));
    },
  };
}
