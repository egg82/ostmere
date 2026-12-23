// The way in from the work page: the player's day with its mix drawn small.
import { el } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { hueOf } from "./bar";
import { WHOLE } from "./shares";

export function dayEntry(ctx: ScreenContext, open: (owner: string) => void): { node: HTMLElement; draw(view: View): void } {
  const node = el("button", "to-day");
  node.type = "button";
  let owner = "";
  node.addEventListener("click", () => { open(owner); });
  return {
    node,
    draw: (view) => {
      const day = view.days[0];
      node.hidden = !day || view.mixes.length === 0;
      if (!day) return;
      owner = day.owner;
      const mix = view.mixes.find((m) => m.mix === (day.running ?? day.active));
      const strip = el("span", "twice-strip");
      strip.append(...(mix?.parts ?? []).map((p, i) => {
        const seg = el("span", `twice-seg ${hueOf(i)}`);
        seg.style.width = `${(p.share / WHOLE) * 100}%`;
        return seg;
      }));
      node.replaceChildren(el("span", "to-day-name", ctx.word("your_day")), " ", el("span", "to-day-mix", mix?.name ?? ""), strip);
    },
  };
}
