// The way in from the work page: the player's day with its mix drawn small.
import { el } from "../../ui/dom";
import { partOpen } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { hueOf } from "./bar";
import type { Drafts } from "./drafts";
import { WHOLE } from "./shares";

/** Whose day it is, by the word for a person or for a crew. */
export function dayName(ctx: ScreenContext, day: View["days"][number]): string {
  return day.is_crew ? ctx.word("day_of_crew", { crew: day.name }) : ctx.word("day_of", { person: day.name });
}

export function dayEntry(ctx: ScreenContext, drafts: Drafts, open: (owner: string) => void): { node: HTMLElement; draw(view: View): void } {
  const node = el("button", "to-day");
  node.type = "button";
  let owner = "";
  node.addEventListener("click", () => { open(owner); });
  return {
    node,
    draw: (view) => {
      const day = view.days[0];
      node.hidden = !day || !partOpen(view, "mix");
      if (!day) return;
      owner = day.owner;
      const mix = view.mixes.find((m) => m.mix === day.active);
      const name = mix?.name ?? (view.mixes.length === 0 ? ctx.word("new_mix") : "");
      const waits = view.opened !== null && mix !== undefined && day.running === null;   // a tapped card has the hands, and the mix has them back after it
      const said = [...(name ? [waits ? ctx.word("mix_after", { mix: name }) : name] : []), ...(drafts.has(mix?.mix ?? "") ? [ctx.word("draft")] : [])].join(" \u00b7 ");
      const strip = el("span", "twice-strip");
      strip.append(...(mix?.parts ?? []).map((p, i) => {
        const seg = el("span", `twice-seg ${hueOf(i)}`);
        seg.style.width = `${(p.share / WHOLE) * 100}%`;
        return seg;
      }));
      node.classList.toggle("waits", waits);
      node.classList.toggle("first", view.opened !== null && view.mixes.length === 0);   // today's page has an amber button for it over the cards
      node.replaceChildren(el("span", "to-day-name", ctx.word("your_day")), " ", el("span", "to-day-mix", said), strip);
    },
  };
}
