// Who is on an open card, when it ends or lands, and what a full store wastes on it.
import { el } from "../../ui/dom";
import { face } from "../scene/face";
import { heldAt, itemsHeld, itemsRate } from "../shell/amounts";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import { named } from "../talk/leads";
import { fullOf, whenText, workersOf, type Card } from "./facts";
import type { Part } from "./parts";

const HOUR = 3600;

export function whoPart(ctx: ScreenContext): Part {
  const node = el("section", "who-when");
  return {
    node,
    draw: ({ card, view, here }) => {
      const on = card.out.length > 0 ? card.out : workersOf(view, card.card);
      const people = el("ul", "on-it");
      for (const t of on) {
        const row = el("li", "one-on-it");
        const drawn = view.people.find((p) => p.person === t.id)?.face ?? null;
        row.append(face(ctx.art, t.id, drawn, t.name), el("span", "", ""));
        row.lastElementChild!.append(named(ctx, view, "person", t.id, t.name, here));
        people.append(row);
      }
      const facts = [whenText(ctx, card), ...landing(ctx, view, card), ...fullOf(view, card.card).flatMap((f) => [
        ctx.word("store_full", { item: f.name }), ctx.word("wasted", { n: itemsRate(f.wasted * HOUR), item: f.name })])];
      node.replaceChildren(...(on.length > 0 ? [people] : []), ...facts.filter((f) => f !== null).map((f) => el("p", "when", f)));
      node.hidden = node.childElementCount === 0;
    },
  };
}

function landing(ctx: ScreenContext, view: View, card: Card): string[] {
  const lands = view.landings.find((l) => l.card === card.card);
  if (!lands) return [];
  const when = lands.lands_at === null ? ctx.word("goal_never") : ctx.word("goal_in", { d: span(lands.lands_at - ctx.now()) });
  const store = lands.short_of && view.stores.find((s) => s.store === lands.short_of?.id);
  if (!store?.now) return [when];
  return [`${when}, ${ctx.word("goal_limited", { store: store.name, n: itemsHeld(heldAt(store.now, ctx.now())) })}`];
}
