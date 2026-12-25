// Who is on an open card, when it ends, and what a full store wastes on it.
import { el } from "../../ui/dom";
import { face } from "../scene/face";
import { hoursOf } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import { named } from "../talk/leads";
import { fullOf, wastedText, whenText, workersOf, type Card } from "./facts";
import type { Part } from "./parts";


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
      const facts = [restsText(ctx, card), ...fullOf(view, card.card).flatMap((f) => [
        ctx.word("store_full", { item: f.name }), wastedText(ctx, f)])];
      node.replaceChildren(...(on.length > 0 ? [people] : []), ...facts.filter((f) => f !== null).map((f) => el("p", "when", f)));
      node.hidden = node.childElementCount === 0;
    },
  };
}

/** The time left, and beside it how many hours of work a day go into the card, while a mix feeds it (SC24). */
function restsText(ctx: ScreenContext, card: Card): string | null {
  const when = whenText(ctx, card);
  return when !== null && card.work_a_day !== null ? `${when} ${ctx.word("time_rests", { h: hoursOf(card.work_a_day / 3600) })}` : when;
}
