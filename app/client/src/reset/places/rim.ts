// The Rim screen (SC36): which place goes short first, then a bar for each, the one that goes short soonest at the top. What
// has arrived is solid and what is on the road is striped, each with its number. Its own words stand here and nowhere else.
import { el, keyed, setText } from "../../ui/dom";
import { itemsHeld, itemsNeeded } from "../shell/amounts";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { ledTo, named } from "../talk/leads";
import { fill } from "./townsrow";

type Need = View["needs"][number];

/** The one that goes short first is first; those that don't keep the server's order. */
export const soonest = (needs: readonly Need[]): Need[] =>
  [...needs].sort((a, b) => (a.short_at ?? Infinity) - (b.short_at ?? Infinity) || a.row - b.row);

/** A part of the bar, as a share of what is needed, in what room is left of it. */
function share(part: number, taken: number, needs: number): number {
  return needs > 0 ? Math.min(part, Math.max(0, needs - taken)) / needs : 0;
}

function counted(kind: string, words: string): HTMLElement {
  const node = el("span", `rim-count ${kind}`);
  const key = el("i", "rim-key");
  key.setAttribute("aria-hidden", "true");
  node.append(key, words);
  return node;
}

interface Bar { node: HTMLElement; draw(view: View, need: Need): void }

/** The place's name is to tap, so its line is kept; the rest is what has moved. */
function bar(ctx: ScreenContext): Bar {
  const row = el("li", "rim-bar"), name = el("p", "rim-name"), of = el("span", "rim-of"), track = el("div", "rim-track"), numbers = el("p", "rim-numbers");
  track.setAttribute("aria-hidden", "true");
  row.append(name, track, numbers);
  return {
    node: row,
    draw: (view, need) => {
      const { place } = need;
      fill(name, [need.name, ledTo(view, place === null ? [] : [{ to: "place", id: place, words: need.name }])],
        () => [place === null ? need.name : named(ctx, view, "place", place, need.name), of]);
      setText(of, ctx.word("bar_need", { n: itemsHeld(need.arrived_units), all: itemsNeeded(need.needs_units) }));
      track.replaceChildren(...([["arrived", share(need.arrived_units, 0, need.needs_units)],
        ["on-road", share(need.on_road_units, need.arrived_units, need.needs_units)]] as const).map(([kind, part]) => {
        const done = el("i", `rim-fill ${kind}`);
        done.style.width = `${100 * part}%`;
        return done;
      }));
      numbers.replaceChildren(counted("arrived", ctx.word("arrived", { n: itemsHeld(need.arrived_units) })), " ",
        counted("on-road", ctx.word("on_road", { n: itemsHeld(need.on_road_units) })));
    },
  };
}

export function rimPage(ctx: ScreenContext): Screen {
  const node = el("div", "rim-page");
  const title = el("h1", "screen-title");
  const top = el("div", "rim-words");
  const first = el("p", "rim-first");
  const bars = el("ul", "rim-bars");
  const under = el("div", "rim-words");
  node.append(title, top, first, bars, under);
  let rows = new Map<string, Bar>();
  return {
    node,
    draw: (view) => {
      setText(title, ctx.word("heading/rim"));
      const ordered = soonest(view.needs);
      const short = ordered.find((n) => n.short_at !== null);
      setText(first, short ? ctx.word("first_short", { place: short.name }) : ctx.word("none_short"));
      const key = (n: Need): string => `${n.row}/${n.place ?? n.name}`;
      rows = keyed(bars, ordered, key, rows, () => bar(ctx));
      for (const n of ordered) rows.get(key(n))!.draw(view, n);
      top.replaceChildren(...view.rim_top.map((t) => el("p", "", t)));
      under.replaceChildren(...view.rim_under.map((t) => el("p", "", t)));
      const opened = view.screens.find((s) => s.screen === "needs");
      if (opened) ctx.fresh.open("needs", opened.new);
    },
  };
}
