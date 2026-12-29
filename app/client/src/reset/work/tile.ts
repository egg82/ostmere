// What stands on a card's row: its stages, what it asks for, what it gives, and the time. Nothing here is a control.
import type { Wire } from "../../api/reset";
import { el, setText } from "../../ui/dom";
import { hueOf } from "../mixes/bar";
import { shareIn } from "../mixes/shares";
import { fill } from "../places/townsrow";
import { given, taken } from "../head/moves";
import { lasts } from "../head/rates";
import { itemsRate, underWritten } from "../shell/amounts";
import { counted, tileTime } from "../shell/clock";
import { reasons } from "../shell/refusal";
import { keptNow } from "../party/hurt";
import type { ScreenContext, View } from "../shell/screen";
import { atHour, type Card, endsOf, fullOf, handsOn, held, lies, runOf, shortBy, stepLeft, whenText, worked } from "./facts";
import { cantStart, everyDay } from "./every/day";
import type { Change } from "./looked";
import { mark } from "./mark";

/** How many of the things it asks for a tile has room for (ruling 587). */
const MOST_ASKED = 4;

/** The row's classes. Filled ("running") and raised ("ready") don't depend on each other; "unready" is dimmed, as is "busy", where
 *  only the hands keep it and a tap can't put it in Next either. `can`: a tap starts it, takes it up again, or opens what it asks
 *  first. `next`: a tap puts it in Next. */
export function statesOf(view: View, card: Card, can: boolean, next: boolean): Record<"running" | "ready" | "busy" | "unready", boolean> {
  if (everyDay(card)) {
    const unready = cantStart(view, card), taken = !unready && held(view, card);
    return { running: card.hour ? atHour(view, card) : worked(view, card), ready: !unready && !taken && !lies(card), busy: taken && !next, unready };
  }
  const running = card.hour ? atHour(view, card) : worked(view, card), flat = !running && !can, taken = flat && !cantStart(view, card) && held(view, card);
  return { running, ready: can, busy: taken && !next, unready: flat && !taken };
}

/** The hue of the line of the player's running mix that has this job, as the mix's own row has it. A stopped mix has none. */
export function mixHue(view: View, card: Card): string | null {
  const on = view.mixes.find((m) => m.mix === view.days[0]?.running);
  if (!on || on.retired !== null) return null;
  const i = on.parts.findIndex((p) => (p.kind === "card" ? p.card === card.card : p.kind === "mix" && shareIn(view.mixes, p.mix, card.card) > 0));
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
    : "";
  return [text, ...(changes.has("new_stage") ? [changed(ctx, "new_stage")] : [])];
}

/** What it asks for, a line each: a store with what there is now and after, or of what is asked while it is short, then what else it waits for. Past four the short
 *  ones go first, and a last line says how many others there are. That other work has the hands is said by its grey alone. None while the player's hands are on it, or a load lies there. */
export function needsOf(ctx: ScreenContext, view: View, card: Card, changes: ReadonlySet<Change>): HTMLElement[] {
  const rows: HTMLElement[] = [];
  if (card.count !== null) rows.push(el("span", "card-need", card.count));
  const done = atHour(view, card);
  const hour = card.hour?.price.filter((p) => !underWritten(p.need_units)).map((p) => hourTaken(ctx, p, done)) ?? [];
  if (handsOn(view, card) || lies(card)) return [...rows, ...hour];
  // what the job's pile holds all of is said by the opened card alone
  const price = card.price.filter((p) => !(p.need_units > 0 && p.laid_units >= p.need_units)).map((p) => priceOf(ctx, view, p));
  const next = card.stages.find((s) => s.stage === card.stage && !s.done);
  const waits = new Set(card.needs_home && card.most === 0 ? [] : [...(card.unfilled ? [ctx.word(card.unfilled)] : []), ...(card.blocked?.unfelt ? [ctx.word("rule_not", { what: card.blocked.unfelt })] : []), ...(card.blocked?.reason && !held(view, card) ? [card.blocked.reason] : []), ...(card.blocked?.unmet ?? []), ...reasons(ctx, { blocked: null, cannot_go: keptNow(ctx, view, card, true) }), ...(card.unmet_need ? [card.unmet_need] : []), ...(next?.waits ?? [])]);
  const asked = [...hour, ...price, ...Array.from(waits, (w) => stepOf(ctx, card, w))];
  const short = (row: HTMLElement): boolean => row.classList.contains("short");
  const shown = asked.length <= MOST_ASKED ? asked : [...asked.filter(short), ...asked.filter((r) => !short(r))].slice(0, MOST_ASKED);
  if (asked.length > shown.length) shown.push(el("span", "card-need others", `+${asked.length - shown.length}`));
  if (changes.has("price")) shown[0]?.append(changed(ctx, "price"));
  // the need that was met has gone: its mark stands with what else is asked for, and by itself the card's own says it
  if (changes.has("need_met") && shown.length > 0) shown.push(changed(ctx, "need_met"));
  // under what it waits for, and never one of those that are counted off past four
  if (card.goes_at !== null) shown.push(el("span", "card-need", ctx.word("goes_in", { t: counted(card.goes_at - ctx.now()) })));
  return [...rows, ...shown];
}

/** A store that is asked for: what there is now and after, or of what is asked while it is short, which is red. */
export function priceOf(ctx: ScreenContext, view: View, p: Wire["Price"]): HTMLElement {
  const [pre = "", post = ""] = ctx.word("wait/store", { store: p.name, n: MARK }).split(MARK);
  const row = el("span", "card-need");
  row.append(pre, taken(ctx, view, p), post);
  row.classList.toggle("short", shortBy(p) > 0);
  return row;
}

/** "roots −6 an hour". */
function hourTaken(ctx: ScreenContext, p: Wire["Price"], done: boolean): HTMLElement {
  const row = el("span", "card-need");
  row.append(`${p.name} `, el("b", "need-have", ctx.word("per_hour", { n: `\u2212${itemsRate(p.need_units)}` })));
  row.classList.toggle("short", !done && shortBy(p) > 0);
  return row;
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

/** Stands for the number in a word, to set it apart wherever the word has it. */
const MARK = "\u0001";

/** " · have 4". */
function haveOf(ctx: ScreenContext, have: string): (Node | string)[] {
  const [pre = "", post = ""] = ctx.word("wait/have", { have: MARK }).split(MARK);
  return [pre, el("b", "need-have", have), post];
}

/** A store that a job makes. `row` is the Stores page's, which has none of a store that the town has never had. */
export interface Made { store: string; name: string; row: View["stores"][number] | undefined }

/** The stores it makes, had or not (SC80), with those whose overflow wastes its work. */
export function madeBy(view: View, card: Card): Made[] {
  const wasting = fullOf(view, card.card);
  const had = view.stores.filter((s) => card.gives.some((g) => g.id === s.store) || wasting.some((f) => f.store === s.store));
  return [...had.map((s) => ({ store: s.store, name: s.name, row: s })),
    ...card.gives.filter((g) => !view.stores.some((s) => s.store === g.id)).map((g) => ({ store: g.id, name: g.name, row: undefined }))];
}

/** The stores it makes, now and after where it is sure how much comes; each that is full says so, or which build takes it (863), as does one whose overflow wastes its work. */
export function givesOf(ctx: ScreenContext, view: View, card: Card): HTMLElement[] {
  const wasting = new Set(fullOf(view, card.card).map((f) => f.store)), made = madeBy(view, card);
  const waits = card.no_room && !worked(view, card);
  return made.flatMap((s, i) => {
    const full = wasting.has(s.store) || fullFor(ctx, card, s), moved = full ? null : given(ctx, view, card, s);
    const units = full ? 0 : card.hour?.makes.find((m) => m.store === s.store)?.units ?? 0;
    const rate = units && !underWritten(units) ? [el("b", "", ctx.word("per_hour", { n: `+${itemsRate(units)}` }))] : null;
    const name = el("span", "card-give", full || moved || rate || i > 0 ? s.name : `\u2192 ${s.name}`);
    if (moved ?? rate) name.append(" ", ...(moved ?? rate)!);
    const said = full && card.laid_for ? ctx.word("laid_by", { card: card.laid_for.name }) : ctx.word("full");
    return full ? [name, el("span", waits ? "card-full no-room" : "card-full", said)] : [name];
  });
}

/** At its limit now. */
const fullHere = (ctx: ScreenContext, made: Made): boolean => made.row !== undefined && lasts(ctx, made.row)?.shape === "full";

/** Full, to what the card makes of it: never to a load that goes in whole. */
export const fullFor = (ctx: ScreenContext, card: Card, made: Made): boolean => !card.makes_whole.includes(made.store) && fullHere(ctx, made);

/** The end of the step that the hands are on, else what the next tap takes, else what is left of it: the time alone (SC23). */
export function footOf(ctx: ScreenContext, view: View, card: Card): string {
  const step = stepLeft(ctx, card);
  if (step !== null) return step;
  if (card.tap_takes !== null) return tileTime(card.tap_takes);
  if (card.nobody_on || card.hour) return "";   // the row shows it: no fill, and a bar that stands still
  if (card.back_at !== null && !runOf(view, card)) return whenText(ctx, card)!;
  const ends = endsOf(card);
  if (ends !== null) return counted(ends - ctx.now());
  return card.work > 0 ? tileTime(card.work) : "";
}

/** The row's time, in `time` within `foot`, and before it a plus where a tap of the row would put the job in Next (SC23): `toNext`
 *  says so to a screen reader. */
export function drawFoot(ctx: ScreenContext, row: Record<"foot" | "time" | "toNext", HTMLElement>, says: string, next: boolean): void {
  fill(row.time, [says, next], () => {
    const sign = el("span", "foot-next");
    sign.setAttribute("aria-hidden", "true");
    return [...(next ? [sign] : []), ...(says ? [says] : [])];
  });
  setText(row.toNext, next ? `${ctx.word("when_ready")} ` : "");
  row.foot.classList.toggle("to-next", next);
  row.time.hidden = !says && !next;
}

// The one steady ring, on the card that the engine says is the next to tap. A question that waits has the page's one outline, so it hides this.
export const ring = (node: HTMLElement, card: Card, view: View): void => {
  node.classList.toggle("glow", card.glows && view.questions.length === 0);
};
