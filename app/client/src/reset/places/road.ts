// A road's page (SC35): where the next raid would go, what it would take or that it would be turned away, what guards it and what
// each paid guard costs, in that order. It is a forecast, and its words say "would". A sentence whose word is missing is left out,
// and a guard whose cost the payload leaves out has none shown. A raid on the camp says only where it goes. The sheets' words that
// stand on the page come first, and are all of it where there is no forecast. What is picked for the road comes last.
import { el, only, setText } from "../../ui/dom";
import { pickerPart } from "../party/settings";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { itemsNeeded, nameFor } from "../shell/amounts";
import { priceText, workText } from "../work/facts";

type Road = View["roads"][number];

function guardRow(ctx: ScreenContext, guard: Road["guards"][number]): HTMLElement {
  const row = el("li", "road-guard");
  row.append(el("p", "guard-name", guard.name));
  const cost = guard.costs ? [priceText(guard.costs), guard.work > 0 ? workText(ctx, guard.work) : ""].filter(Boolean).join(", ") : "";
  if (cost) row.append(el("p", "guard-cost", ctx.word("raid_cost", { cost })));
  return row;
}

function forecast(ctx: ScreenContext, road: Road): HTMLElement[] {
  const { raids, turned, standing } = road;
  const where = raids?.name ? [el("p", "raid-where", ctx.word("raid_where", { place: raids.name }))] : [];
  if (raids?.id === "camp") return where;
  const takes = turned ? (turned.name ? [el("p", "raid-turned", turned.name)] : []) : road.loses.map((a) => {
    const n = itemsNeeded(a.units);
    return el("p", "raid-takes", ctx.word("raid_takes", { n, item: nameFor(a, n) }));
  });
  const stands = standing.flatMap((s) => (s.name ? [el("p", "raid-guard", ctx.word("raid_guard", { who: s.name }))] : []));
  const nobody = raids && standing.length === 0 ? [el("p", "raid-unguarded", ctx.word("raid_unguarded"))] : [];
  const guards = el("ul", "road-guards");
  guards.append(...road.guards.map((g) => guardRow(ctx, g)));
  return [...where, ...takes, ...stands, ...nobody, guards];
}

export function roadPage(ctx: ScreenContext, id: string): Screen {
  const node = el("div", "road-page");
  const title = el("h1", "screen-title");
  const head = el("h2", "group-title");
  const body = el("div", "road-body");
  const picker = pickerPart(ctx, (_, option) => ({ kind: "size_carts", small: option === "small" }));
  node.append(title, head, body, picker.node);
  return {
    node,
    draw: (view) => {
      const road = view.roads.find((r) => r.road === id);
      setText(title, road?.name ?? "");
      setText(head, ctx.word("heading/next_raid"));
      const said = (road?.posted ?? []).map((t) => el("p", "road-words", t));
      only(body, [...said, ...(road?.forecast ? forecast(ctx, road) : [])]);
      head.hidden = !road?.forecast;
      picker.draw(road?.settings ?? [], view, null);
    },
  };
}
