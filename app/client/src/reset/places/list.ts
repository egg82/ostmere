// The map's tab: the drawn map (map.ts), the ways to the Rim and to each road's page, then every place with a page. A row opens its
// place as its mark on the map does, over the tab (visits.ts), and the page of the one the player was last at stands under them, so
// that one is a tap from anywhere (SC1). A place that is finished or shut is one line saying what it became (SC33).
import { el, keyed, setText, tapFeedback } from "../../ui/dom";
import type { TabContext } from "../shell/home";
import type { Screen, View } from "../shell/screen";
import { DrawnMap } from "./map";
import { placePage } from "./page";
import { TOWN } from "./town";
import { Ways } from "./ways";
import { opens } from "../sound/press";

export function placesTab(ctx: TabContext): Screen & { fresh(view: View): number } {
  const node = el("div", "places-tab");
  const list = el("nav", "place-list");
  const under = el("div");
  let rows = new Map<string, { node: HTMLButtonElement }>();
  let up: { id: string; screen: Screen } | null = null;
  let shown: View | null = null;
  const map = new DrawnMap(ctx, () => { if (shown) { draw(shown); ctx.recount(); ctx.turned(); } });
  const ways = new Ways(ctx);
  node.append(map.node, ways.node, list, under);

  function draw(view: View): void {
    shown = view;
    // the town's page is the Town tab's alone; a reload from before that could still name it
    const last = view.places.find((p) => p.place === ctx.visited.place && p.place !== TOWN)?.place ?? null;
    if (last !== (up?.id ?? null)) {
      up?.screen.left?.();
      up = last === null ? null : { id: last, screen: placePage(ctx, last) };
      under.replaceChildren(...(up ? [up.screen.node] : []));
    }
    up?.screen.draw(view);
    map.draw(view);
    ways.draw(view);
    // the finished stand last: each takes a whole line, which among the others would break their row
    const listed = [...view.places].sort((a, b) => Number(a.became !== null) - Number(b.became !== null));
    rows = keyed(list, listed, (p) => p.place, rows, (p) => {
      const button = el("button", "place-row");
      button.type = "button";
      button.dataset["place"] = p.place;
      opens(button);
      button.addEventListener("click", () => { tapFeedback(); ctx.goTo({ page: "place", id: p.place }); });
      return { node: button };
    });
    for (const p of view.places) {
      const row = rows.get(p.place)!.node;
      const name = el("span", "place-name");
      setText(name, p.name);
      if (ctx.fresh.marked(p.place, p.new)) name.append(" ", el("span", "news", ctx.word("new_entry")));
      row.replaceChildren(name, ...(p.became === null ? [] : [el("span", "place-became", p.became)]));
      row.classList.toggle("finished", p.became !== null);
      if (p.place === ctx.visited.place) row.setAttribute("aria-current", "true");
      else row.removeAttribute("aria-current");
    }
  }
  return { node, draw, where: () => (up ? `map/${up.id}` : "map"), fresh: (view) => map.fresh(view), left: () => up?.screen.left?.() };
}
