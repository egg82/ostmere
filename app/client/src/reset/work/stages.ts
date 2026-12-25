// An open card's stages in order, with what each takes, what is in the pile and what the next waits for (SC25, EN35, EN37), and the
// price, now and after the next tap (SC26). A card with one stage or none has the price alone.
import { el, keyed, only, rekey, setText } from "../../ui/dom";
import { itemsHeld, itemsNeeded } from "../shell/amounts";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import { fill } from "../places/townsrow";
import { ledTo, named } from "../talk/leads";
import { needed, priceText, shortBy, type Card } from "./facts";
import type { Change } from "./looked";
import { markOf } from "./mark";
import type { Part } from "./parts";

export function stagesPart(ctx: ScreenContext): Part {
  const node = el("section", "stages");
  const list = el("ol", "stage-list");
  const alone = priceBlock(ctx);
  let rows = new Map<string, StageRow>();
  return {
    node,
    draw: ({ card, changes, view }) => {
      const next = card.stages.find((s) => s.stage === card.stage && !s.done);
      const waits = next?.waits ?? [];
      if (card.stages.length < 2) { only(node, [...alone.draw(view, card, changes), ...waits.map((w) => el("p", "waits", w))]); return; }
      rows = keyed(list, card.stages, (s) => String(s.stage), rows, () => stageRow(ctx));
      for (const s of card.stages) rows.get(String(s.stage))!.draw(s, s === next, view, card, changes);
      only(node, [list]);
    },
  };
}

interface StageRow { node: HTMLElement; draw(s: Card["stages"][number], now: boolean, view: View, card: Card, changes: ReadonlySet<Change>): void }

function stageRow(ctx: ScreenContext): StageRow {
  const node = el("li"), price = priceBlock(ctx);
  return {
    node,
    draw: (s, now, view, card, changes) => {
      node.className = s.done ? "job-stage done" : now ? "job-stage now" : "job-stage later";   // `stage` is the frame's column, and its css would clip this
      const top = el("p", "stage-top");
      top.append(el("span", "stage-n", String(s.stage)), ...(s.done || now ? [el("span", "stage-state", ctx.word(s.done ? "stage_done" : "stage_next"))] : []));
      if (now) { top.append(...markOf(ctx, changes, "new_stage", "need_met")); node.setAttribute("aria-current", "step"); }
      else node.removeAttribute("aria-current");
      only(node, [top, ...(now ? [...s.waits.map((w) => el("p", "waits", w)), ...price.draw(view, card, changes)] : [el("p", "takes", priceText(s.takes))])]);
    },
  };
}

/** The price, now and after the next tap. `draw` gives what of it there is to show. */
function priceBlock(ctx: ScreenContext): { draw(view: View, card: Card, changes: ReadonlySet<Change>): HTMLElement[] } {
  const title = el("p", "price-title"), rows = el("ul", "price"), work = el("li", "price-row work");
  let priced = new Map<string, { node: HTMLElement }>();
  return {
    draw: (view, card, changes) => {
      if (card.price.length === 0 && card.work === 0 && card.price_if_tapped === null) return [];
      const marks = markOf(ctx, changes, "price");
      title.replaceChildren(...marks);
      const lines = card.price.map((p, at) => ({ p, key: `${at}/${p.store}` }));
      priced = rekey(lines, (l) => l.key, priced, () => ({ node: el("li") }));
      for (const l of lines) priceRow(ctx, view, l.p, priced.get(l.key)!.node);
      const hours = Math.round(card.work / 360) / 10;
      setText(work, card.work < 360 ? span(card.work) : `${hours} ${ctx.word(hours === 1 ? "hours" : "many/hours")}`);
      only(rows, [...Array.from(priced.values(), (r) => r.node), ...(card.work > 0 ? [work] : [])]);
      const then = card.price_if_tapped;
      const both = then === null ? [] : [el("p", "price-both", ctx.word("price_now", { n: priceText(needed(card)) })), el("p", "price-both then", ctx.word("price_after", { n: priceText(then) }))];
      return [...(marks.length > 0 ? [title] : []), rows, ...both];
    },
  };
}

/** The store's name is to tap, so it is kept; what there is of it moves. */
function priceRow(ctx: ScreenContext, view: View, p: Card["price"][number], row: HTMLElement): void {
  if (row.childElementCount === 0) row.append(el("span", "price-name"), el("span", "price-n"), el("span", "pile"));
  const [name, n, bar] = Array.from(row.children) as HTMLElement[];
  row.className = shortBy(p) > 0 ? "price-row short" : "price-row";
  fill(name!, [p.name, ledTo(view, [{ to: "store", id: p.store, words: p.name }])], () => [named(ctx, view, "store", p.store, p.name)]);
  setText(n!, p.have_units === null ? itemsNeeded(p.need_units) : ctx.word("amount", { n: itemsHeld(p.have_units), cap: itemsNeeded(p.need_units) }));
  bar!.style.setProperty("--full", String(Math.min(1, 1 - shortBy(p) / p.need_units)));
}
