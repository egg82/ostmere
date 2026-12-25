// An open card's stages in order, with what each takes, what is in the pile and what the next waits for (SC25, EN35, EN37), and the
// price (SC26). A card with one stage or none has the price alone.
import { el, keyed, only, rekey, setText } from "../../../ui/dom";
import type { ScreenContext, View } from "../../shell/screen";
import { needed, priceText, workText, type Card } from "../facts";
import type { Change } from "../looked";
import { markOf } from "../mark";
import { moveRow, movesOf } from "./moved";
import type { Part } from "../parts";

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

/** What it takes and what it gives, a row for each store, and the price after the next tap. `draw` gives what of it there is to show. */
function priceBlock(ctx: ScreenContext): { draw(view: View, card: Card, changes: ReadonlySet<Change>): HTMLElement[] } {
  const title = el("p", "price-title"), rows = el("ul", "price"), work = el("li", "price-row work");
  let moved = new Map<string, { node: HTMLElement }>();
  return {
    draw: (view, card, changes) => {
      const lines = movesOf(ctx, view, card);
      if (lines.length === 0 && card.work === 0 && card.price_if_tapped === null) return [];
      const marks = markOf(ctx, changes, "price");
      title.replaceChildren(...marks);
      moved = rekey(lines, (l) => l.key, moved, () => ({ node: el("li") }));
      for (const l of lines) moveRow(ctx, view, l, moved.get(l.key)!.node);
      setText(work, workText(ctx, card.work));
      only(rows, [...Array.from(moved.values(), (r) => r.node), ...(card.work > 0 ? [work] : [])]);
      const then = card.price_if_tapped;
      const both = then === null ? [] : [el("p", "price-both", ctx.word("price_now", { n: priceText(needed(card)) })), el("p", "price-both then", ctx.word("price_after", { n: priceText(then) }))];
      return [...(marks.length > 0 ? [title] : []), rows, ...both];
    },
  };
}
