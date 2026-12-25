// What stands on a card's tile, in today's classes and nesting (src/ui/cards/cardrow.ts, css/cards.css): how many times, what it asks
// for, and the time. Nothing here is a control.
import { el } from "../../ui/dom";
import { hueOf } from "../mixes/bar";
import { itemsHeld, itemsNeeded } from "../shell/amounts";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import { type Card, fullOf, going, held, leftText, runOf, shortBy, whenText } from "./facts";
import type { Change } from "./looked";
import { mark } from "./mark";

export const STATES = ["ready", "unready", "busy", "running"] as const;
/** How many of the things it asks for a tile has room for (ruling 587). */
const MOST_ASKED = 4;

/** `can`: a tap starts it, or opens what it asks first. */
export function stateOf(view: View, card: Card, can: boolean): (typeof STATES)[number] {
  if (going(view, card)) return "running";
  return can ? "ready" : held(view, card) ? "busy" : "unready";
}

/** The player's mix has the hands on this line. */
const mixOn = (card: Card): boolean => card.queue_as === "run" && card.done_work !== null;

/** The hue of its line in the running mix, as the mix's own row has it. */
export function mixHue(view: View, card: Card): string | null {
  if (!mixOn(card)) return null;
  const on = view.days.flatMap((d) => view.mixes.find((m) => m.mix === d.running)?.parts ?? []);
  const i = on.findIndex((p) => p.kind === "card" && p.card === card.card);
  return i < 0 ? null : hueOf(i);
}

/** The mark on the part that changed: a square, and its word for a screen reader. */
function changed(ctx: ScreenContext, change: Change): HTMLElement {
  const said = mark(ctx, change);
  said.className = "heard-only";
  const node = el("span", "part-new");
  node.append(said);
  return node;
}

export function countOf(ctx: ScreenContext, card: Card, changes: ReadonlySet<Change>): (Node | string)[] {
  const text = card.stages.length > 1
    ? ctx.word("amount", { n: String(card.stages.filter((s) => s.done).length), cap: String(card.stages.length) })
    : card.times ? String(card.times) : "";
  return [text, ...(changes.has("new_stage") ? [changed(ctx, "new_stage")] : [])];
}

/** What it asks for, a line each: a store with what there is while it is short, then what else it waits for. Past four the short
 *  ones go first, and a last line says how many others there are. That other work has the hands is said by its grey alone. None while the player's hands are on it. */
export function needsOf(ctx: ScreenContext, view: View, card: Card, changes: ReadonlySet<Change>): HTMLElement[] {
  const rows: HTMLElement[] = [];
  if (card.count !== null) rows.push(el("span", "card-need", card.count));
  for (const f of fullOf(view, card.card)) rows.push(el("span", "card-need full", ctx.word("store_full", { item: f.name })));
  if (runOf(view, card)) return rows;
  const price = card.price.map((p) => {
    const row = el("span", "card-need", ctx.word("wait/store", { store: p.name, n: itemsNeeded(p.need_units) }));
    if (shortBy(p) > 0) {
      row.classList.add("short");
      if (p.have_units !== null) row.append(...haveOf(ctx, itemsHeld(p.have_units)));
    }
    return row;
  });
  const next = card.stages.find((s) => s.stage === card.stage && !s.done);
  const waits = new Set([...(card.blocked?.reason && !held(view, card) ? [card.blocked.reason] : []), ...(card.blocked?.unmet ?? []), ...(card.unmet_need ? [card.unmet_need] : []), ...(next?.waits ?? [])]);
  const asked = [...price, ...Array.from(waits, (w) => stepOf(ctx, card, w))];
  const short = (row: HTMLElement): boolean => row.classList.contains("short");
  const shown = asked.length <= MOST_ASKED ? asked : [...asked.filter(short), ...asked.filter((r) => !short(r))].slice(0, MOST_ASKED);
  if (asked.length > shown.length) shown.push(el("span", "card-need others", `+${asked.length - shown.length}`));
  if (changes.has("price")) shown[0]?.append(changed(ctx, "price"));
  // the need that was met has gone: its mark stands with what else is asked for, and by itself the card's own says it
  if (changes.has("need_met") && shown.length > 0) shown.push(changed(ctx, "need_met"));
  return [...rows, ...shown];
}

/** One thing it waits for. Where the need came apart, the number there is stands out. */
function stepOf(ctx: ScreenContext, card: Card, words: string): HTMLElement {
  const i = card.blocked?.unmet.indexOf(words) ?? -1;
  const halves = i >= 0 ? card.blocked?.halves[i] : words === card.unmet_need ? card.unmet_halves : null;
  if (!halves || halves.have === null) return el("span", "card-need step short", words);
  const row = el("span", "card-need step short", halves.asked);
  row.append(...haveOf(ctx, String(halves.have)));
  return row;
}

/** " · have 4", with the number set apart wherever the word has it. */
function haveOf(ctx: ScreenContext, have: string): (Node | string)[] {
  const MARK = "\u0001";
  const [pre = "", post = ""] = ctx.word("wait/have", { have: MARK }).split(MARK);
  return [pre, el("b", "need-have", have), post];
}

/** What is left while it is under way, else how long it takes. */
export function footOf(ctx: ScreenContext, view: View, card: Card): string {
  const run = runOf(view, card);
  if (run) return leftText(ctx, view.at + run.work - run.done_work - ctx.now());
  return whenText(ctx, card) ?? (card.work > 0 ? span(card.work) : "");
}

// The one steady ring, on the card that the engine says is the next to tap. A question that waits has the page's one outline, so it hides this.
export const ring = (node: HTMLElement, card: Card, view: View): void => {
  node.classList.toggle("glow", card.glows && view.questions.length === 0);
};
