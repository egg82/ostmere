// An open card's stages in order, with what each takes, what is in the pile and what the next waits for (SC25, EN35, EN37), and the
// price, now and after the next tap (SC26). A card with one stage or none has the price alone.
import { el } from "../../ui/dom";
import { itemsHeld, itemsNeeded } from "../shell/amounts";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import { named } from "../talk/leads";
import { needed, priceText, shortBy, type Card } from "./facts";
import type { Change } from "./looked";
import { markOf } from "./mark";
import type { Part } from "./parts";

export function stagesPart(ctx: ScreenContext): Part {
  const node = el("section", "stages");
  return {
    node,
    draw: ({ card, changes, view }) => {
      const next = card.stages.find((s) => s.stage === card.stage && !s.done);
      const waits = next ? next.waits.map((w) => el("p", "waits", w)) : [];
      if (card.stages.length < 2) { node.replaceChildren(...price(ctx, view, card, changes), ...waits); return; }
      const list = el("ol", "stage-list");
      for (const s of card.stages) {
        const now = s === next;
        const row = el("li", s.done ? "stage done" : now ? "stage now" : "stage later");
        const top = el("p", "stage-top");
        top.append(el("span", "stage-n", String(s.stage)), el("span", "stage-state", ctx.word(s.done ? "stage_done" : now ? "stage_next" : "stage_later")));
        if (now) { top.append(...markOf(ctx, changes, "new_stage", "need_met")); row.setAttribute("aria-current", "step"); }
        row.append(top, ...(now ? [...waits, ...price(ctx, view, card, changes)] : [el("p", "takes", priceText(s.takes))]));
        list.append(row);
      }
      node.replaceChildren(el("h4", "part-title", ctx.word("heading/stages")), list);
    },
  };
}

function priceName(ctx: ScreenContext, view: View, p: Card["price"][number]): HTMLElement {
  const node = el("span", "price-name");
  node.append(named(ctx, view, "store", p.store, p.name));
  return node;
}

function price(ctx: ScreenContext, view: View, card: Card, changes: ReadonlySet<Change>): HTMLElement[] {
  if (card.price.length === 0 && card.work === 0 && card.price_if_tapped === null) return [];
  const title = el("p", "price-title", ctx.word("answer_cost"));
  title.append(...markOf(ctx, changes, "price"));
  const rows = el("ul", "price");
  for (const p of card.price) {
    const row = el("li", shortBy(p) > 0 ? "price-row short" : "price-row");
    const bar = el("span", "pile");
    bar.style.setProperty("--full", String(Math.min(1, 1 - shortBy(p) / p.need_units)));
    row.append(priceName(ctx, view, p), el("span", "price-n", p.have_units === null ? itemsNeeded(p.need_units) : ctx.word("amount", { n: itemsHeld(p.have_units), cap: itemsNeeded(p.need_units) })), bar);
    rows.append(row);
  }
  if (card.work > 0) {
    const hours = Math.round(card.work / 360) / 10;
    rows.append(el("li", "price-row work", card.work < 360 ? span(card.work) : `${hours} ${ctx.word(hours === 1 ? "hours" : "many/hours")}`));
  }
  const then = card.price_if_tapped;
  const both = then === null ? [] : [el("p", "price-both", ctx.word("price_now", { n: priceText(needed(card)) })), el("p", "price-both then", ctx.word("price_after", { n: priceText(then) }))];
  return [title, rows, ...both];
}
