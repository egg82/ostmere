// The jobs and mixes to add, as tiles over the foot. They stay until "Add job" is pressed again.
import { el, keyed, setText } from "../../../ui/dom";
import type { ScreenContext, View } from "../../shell/screen";
import { makes } from "./does";
import { heldAt } from "../../shell/amounts";
import { keyOf, type Ref } from "../shares";

export interface Offer { ref: Ref; name: string }

export function addTiles(ctx: ScreenContext, add: (r: Ref) => void): { node: HTMLElement; draw(view: View, offers: readonly Offer[] | null): void } {
  const node = el("section", "mt-offer");
  const groups = (["card", "mix"] as const).map((kind) => {
    const title = el("h2", "group-title"), tiles = el("div", "mix-tiles");
    node.append(title, tiles);
    return { kind, title, tiles, made: new Map<string, { node: HTMLElement }>() };
  });
  const tile = (ref: Ref): { node: HTMLElement } => {
    const button = el("button", "mix-tile");
    button.type = "button";
    button.dataset["part"] = keyOf(ref);
    button.append(el("span", "tile-name"), " ", el("span", "tile-mark full"));
    button.addEventListener("click", () => { add(ref); });
    return { node: button };
  };
  const isFull = (view: View, ref: Ref): boolean => {
    const s = ref.kind === "card" ? makes(view, ref.id)[0] : undefined;
    return !!s?.now && s.cap !== null && heldAt(s.now, ctx.now()) >= s.cap;
  };
  return {
    node,
    draw: (view, offers) => {
      node.hidden = offers === null || offers.length === 0;
      node.setAttribute("aria-label", ctx.word("add_job"));
      for (const g of groups) {
        const mine = (offers ?? []).filter((o) => o.ref.kind === g.kind);
        g.title.hidden = mine.length === 0;
        setText(g.title, ctx.word(g.kind === "card" ? "heading/rule_jobs" : "heading/rule_mixes"));
        g.made = keyed(g.tiles, mine, (o) => keyOf(o.ref), g.made, (o) => tile(o.ref));
        for (const o of mine) {
          const button = g.made.get(keyOf(o.ref))!.node, mark = button.querySelector<HTMLElement>(".full")!;
          setText(button.querySelector(".tile-name")!, o.name);
          mark.hidden = !isFull(view, o.ref);
          setText(mark, ctx.word("full"));
        }
      }
    },
  };
}
