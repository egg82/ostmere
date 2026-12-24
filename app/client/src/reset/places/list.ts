// The map's tab: the drawn map (map.ts), the ways to the Rim and to each road's page, then every place with a page, and under
// them the page of the one the player was last at, so that one is a tap from anywhere and any other is two (SC1). A finished
// place is one line saying what it became (SC33).
import { noteScreen } from "../../telemetry";
import { el, keyed, setText } from "../../ui/dom";
import type { TabContext } from "../shell/home";
import type { Screen, View } from "../shell/screen";
import { DrawnMap } from "./map";
import { placePage } from "./page";
import { Ways } from "./ways";

export function placesTab(ctx: TabContext): Screen & { fresh(view: View): number } {
  const node = el("div", "places-tab");
  const list = el("nav", "place-list");
  const under = el("div");
  let rows = new Map<string, { node: HTMLButtonElement }>();
  let up: { id: string; screen: Screen } | null = null;
  let shown: View | null = null;
  /** The tab has been away, or a row was tapped: the page under the list is the place the player was last at. */
  let stale = true;
  const map = new DrawnMap(ctx, () => { if (shown) { draw(shown); ctx.recount(); ctx.turned(); } });
  const ways = new Ways(ctx);
  node.append(map.node, ways.node, list, under);

  function draw(view: View): void {
    shown = view;
    const last = view.places.find((p) => p.place === ctx.visited.place) ?? view.places[0];
    if (last && stale && up?.id !== last.place) {
      up?.screen.left?.();
      up = { id: last.place, screen: placePage(ctx, last.place) };
      under.replaceChildren(up.screen.node);
    }
    stale = false;
    up?.screen.draw(view);
    map.draw(view);
    ways.draw(view);
    rows = keyed(list, view.places, (p) => p.place, rows, (p) => {
      const button = el("button", "place-row");
      button.type = "button";
      button.dataset["place"] = p.place;
      button.addEventListener("click", () => { ctx.visited.place = p.place; stale = true; if (shown) draw(shown); ctx.turned(); noteScreen(where()); });
      return { node: button };
    });
    for (const p of view.places) {
      const row = rows.get(p.place)!.node;
      const name = el("span", "place-name");
      setText(name, p.name);
      if (ctx.fresh.marked(p.place, p.new)) name.append(" ", el("span", "news", ctx.word("new_entry")));
      row.replaceChildren(name, ...(p.became === null ? [] : [el("span", "place-became", p.became)]));
      row.classList.toggle("finished", p.became !== null);
      if (p.place === up?.id) row.setAttribute("aria-current", "true");
      else row.removeAttribute("aria-current");
    }
  }
  function where(): string {
    return up ? `map/${up.id}` : "map";
  }
  return { node, draw, where, fresh: (view) => map.fresh(view), left: () => { stale = true; up?.screen.left?.(); } };
}
