// A road's page (SC35): where the next raid would go, what it would take, what guards it and what each guard costs, in that
// order. It is a forecast, and its words say "would". A guard whose cost the payload leaves out has none shown. The sheets' words
// that stand on the page come first, and are all of it where there is no forecast.
import { el, only, setText } from "../../ui/dom";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { ledTo, linked } from "../talk/leads";
import { fill } from "./townsrow";
import { itemsNeeded, nameFor } from "../shell/amounts";
import { priceText } from "../work/facts";

type Road = View["roads"][number];

function guardRow(ctx: ScreenContext, guard: Road["guards"][number]): HTMLElement {
  const row = el("li", guard.on ? "road-guard on" : "road-guard");
  row.append(el("p", "guard-name", guard.on ? ctx.word("raid_guard", { who: guard.name }) : guard.name));
  if (guard.costs?.length) row.append(el("p", "guard-cost", ctx.word("raid_cost", { cost: priceText(guard.costs) })));
  return row;
}

/** `where` is the line with the place to tap, kept from draw to draw. */
function forecast(ctx: ScreenContext, view: View, road: Road, where: HTMLElement): HTMLElement[] {
  const { raids } = road;
  const out: HTMLElement[] = [];
  if (raids?.name) {
    const text = ctx.word("raid_where", { place: raids.name }), links = [{ to: "place" as const, id: raids.id, words: raids.name }];
    fill(where, [text, ledTo(view, links)], () => linked(ctx, view, text, links));
    out.push(where, ...road.loses.map((a) => {
      const n = itemsNeeded(a.units);
      return el("p", "raid-takes", ctx.word("raid_takes", { n, item: nameFor(a, n) }));
    }));
  }
  if (!road.guards.some((g) => g.on)) out.push(el("p", "raid-unguarded", ctx.word("raid_unguarded")));
  const guards = el("ul", "road-guards");
  guards.append(...road.guards.map((g) => guardRow(ctx, g)));
  return [...out, guards];
}

export function roadPage(ctx: ScreenContext, id: string): Screen {
  const node = el("div", "road-page");
  const title = el("h1", "screen-title");
  const head = el("h2", "group-title");
  const body = el("div", "road-body");
  const where = el("p", "raid-where");
  node.append(title, head, body);
  return {
    node,
    draw: (view) => {
      const road = view.roads.find((r) => r.road === id);
      setText(title, road?.name ?? "");
      setText(head, ctx.word("heading/next_raid"));
      const said = (road?.posted ?? []).map((t) => el("p", "road-words", t));
      only(body, [...said, ...(road?.forecast ? forecast(ctx, view, road, where) : [])]);
      head.hidden = !road?.forecast;
    },
  };
}
