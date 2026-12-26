// What a job of the mix does, as the lines of its row: its stores, then the skill it raises, each as it was and as it will be.
import type { Wire } from "../../../api/reset";
import { rateOf, writeRate } from "../../head/rates";
import { itemsHeld, itemsRate, underWritten } from "../../shell/amounts";
import type { ScreenContext, View } from "../../shell/screen";
import { realStores } from "../../shell/parts";
import { el } from "../../../ui/dom";
import { span } from "../../shell/clock";
import { inSaid, landsIn, saying, until, type Until } from "../facts";

type Preview = Wire["Preview"];
type Store = View["stores"][number];
/** How things stood before the edit: today's view, what the server foretold of the mix as saved, or nothing for a mix not saved yet. */
export type Was = Preview | "view" | null;
/** `pending`: the answer to the edit isn't in, so nothing is said of how it will be. */
export interface Sides { view: View; owner: string; was: Was; after: Preview | null; pending?: boolean }
/** `under`: what `left` says after the store's name. */
export interface Line { left: (Node | string)[]; right: (Node | string)[]; name?: string; under?: (Node | string)[] }

const HOUR = 3600;
/** The editor leaves out a rate, or a waste, that is too small to write, on both sides of an edit. */
const unwritten = (now: number, was: number | null | undefined): boolean => underWritten(now * HOUR) && (was === null || was === undefined || underWritten(was * HOUR));
type Word = Parameters<ScreenContext["word"]>[0];
const GAP = "\u0001";
/** Stands where a number isn't known yet. */
export const NOT_YET = "\u2026";

/** "was → now", read out as the two words. The same both ways is said once. */
export function change(ctx: ScreenContext, was: string | null, now: string): HTMLElement {
  const said = el("span", "change");
  if (was === null || was === now) { said.append(el("b", "", now)); return said; }
  const arrow = el("span", "arrow", " \u2192 ");
  arrow.setAttribute("aria-hidden", "true");
  said.append(el("span", "heard-only", `${ctx.word("now")} `), el("span", "was", was), arrow, el("span", "heard-only", ` ${ctx.word("after")} `), el("b", "", now));
  return said;
}

/** A word's template round what stands in its gap. */
export function around(ctx: ScreenContext, word: Word, gaps: Record<string, string>, inside: Node): (Node | string)[] {
  const [head = "", tail = ""] = ctx.word(word, gaps).split(GAP);
  return [head, inside, tail];
}

/** Two times as written, with the unit said once where they share it. */
export function times(ctx: ScreenContext, word: Word, from: string | null, to: string): (Node | string)[] {
  const unit = to.slice(to.lastIndexOf(" "));
  return around(ctx, word, { d: GAP }, change(ctx, from !== null && from !== to && from.endsWith(unit) ? from.slice(0, -unit.length) : from, to));
}

/** "in 30 minutes → …": when something lands, while what it will be isn't known. */
export function soon(ctx: ScreenContext, was: string | null): (Node | string)[] {
  if (was === null) return [change(ctx, null, NOT_YET)];
  return around(ctx, "goal_in", { d: GAP }, change(ctx, was, NOT_YET));
}

function untilNodes(ctx: ScreenContext, was: Until | null, now: Until): (Node | string)[] {
  if (now.over !== undefined) return [el("b", "", now.over)];
  if (now.d === undefined) return now.word === "" ? [] : [el("b", "", ctx.word(now.word))];
  const from = was && was.word === now.word && was.d !== undefined ? saying(ctx, was.d, was.about === true) : null;
  return times(ctx, now.word as Word, from, saying(ctx, now.d, now.about === true));
}

const foretold = (p: Preview | null | "view", store: string): Wire["StoreAfter"] | undefined => (p === "view" || p === null ? undefined : p.stores_after.find((s) => s.store === store));

interface Side { rate: number; until: Until }

/** The store on one side of the edit. Beside an "about" time the rate is that look's average, not this moment's (SC40). */
export function side(ctx: ScreenContext, store: Store, p: Was): Side {
  const then = foretold(p, store.store);
  const as = then ?? { rate: rateOf(store), fills_at: store.fills_at, empties_at: store.empties_at, untimed: store.untimed };
  const said = until(ctx, store, as, then ? (p as Preview).until_at : null);
  return { rate: said.about ? then!.day_rate ?? as.rate : as.rate, until: said };
}

/** The store as it will be and as it was. The view counts at this moment's rate, so beside an answer it stands only while its time
 * is within that answer's look: past it the two would be worked out differently (SC40). */
export function both(ctx: ScreenContext, { was, after }: Sides, store: Store): { now: Side; was: Side | null } {
  const to = after ?? was;
  const now = side(ctx, store, to), before = was === null ? null : side(ctx, store, was);
  const past = store.carted === 0 && was === "view" && typeof to === "object" && to !== null && before!.until.d !== undefined && ctx.now() + before!.until.d > to.until_at;
  return { now, was: past ? null : before };
}

export function wasteIn({ view, owner }: Sides, p: Was, card: string): Wire["Waste"] | null {
  if (p === null) return null;
  const full = p === "view" ? view.days.find((d) => d.owner === owner)?.full : p.rows_full.find((r) => r.owner === owner)?.full;
  return full?.find((w) => w.card === card) ?? null;
}

const fullMark = (ctx: ScreenContext): Node => el("span", "tile-mark full", ctx.word("full"));

/** A store while the edit's answer is out: each figure as it was, and a gap for what it will be. */
function notYet(ctx: ScreenContext, sides: Sides, store: Store, card: string | null, short: boolean): Line {
  const was = sides.was === null ? null : side(ctx, store, sides.was);
  const waste = card === null || short ? null : wasteIn(sides, sides.was, card);
  if (waste && waste.store === store.store) {
    const wasted = around(ctx, "wasted", { n: GAP, item: "" }, change(ctx, itemsRate(waste.wasted * HOUR), NOT_YET)).map((n) => (typeof n === "string" ? n.replace("  ", " ") : n));
    return { left: [`${store.name} `, fullMark(ctx)], right: wasted };
  }
  const until = was?.until;
  const said = !until ? [change(ctx, null, NOT_YET)]
    : until.d !== undefined ? around(ctx, until.word as Word, { d: GAP }, change(ctx, saying(ctx, until.d, until.about === true), NOT_YET))
    : until.over !== undefined ? [change(ctx, until.over, NOT_YET)]
    : until.word === "" ? [] : [change(ctx, ctx.word(until.word), NOT_YET)];
  return {
    left: [said.length > 0 ? `${store.name}, ` : store.name, ...said],
    right: short && until?.word === "full" ? [] : [change(ctx, was && writeRate(was.rate), NOT_YET), ` ${ctx.word("heading/an_hour")}`],
    name: store.name, under: said,
  };
}

/** One store: its name and when it is full or out, or that it is full with what goes to waste; and its rate. `short`: a closed row says no waste. */
export function storeLine(ctx: ScreenContext, sides: Sides, store: Store, card: string | null, short: boolean): Line {
  if (!store.now) return { left: [`${store.name}, ${ctx.word("not_counted")}`], right: [] };
  if (sides.pending) return notYet(ctx, sides, store, card, short);
  const after = sides.after ?? sides.was;
  const waste = card === null ? null : wasteIn(sides, after, card);
  if (waste && waste.store === store.store) {
    const before = wasteIn(sides, sides.was, card!);
    const per = (w: Wire["Waste"]): string => itemsRate(w.wasted * HOUR);
    const wasted = short || unwritten(waste.wasted, before?.wasted) ? [] : around(ctx, "wasted", { n: GAP, item: "" }, change(ctx, before && per(before), per(waste))).map((n) => (typeof n === "string" ? n.replace("  ", " ") : n));
    return { left: [`${store.name} `, fullMark(ctx)], right: wasted };
  }
  const { now, was } = both(ctx, sides, store);
  const full = now.until.word === "full";
  const said = full ? [fullMark(ctx)] : untilNodes(ctx, was?.until ?? null, now.until);
  // "steady" is the whole of it where nothing moved and nothing moves
  const still = now.until.word === "steady" && now.rate === 0 && (was === null || was.rate === 0);
  return {
    left: [said.length > 0 && !full ? `${store.name}, ` : `${store.name} `, ...said],
    right: still || short && full || unwritten(now.rate, was?.rate) ? [] : [change(ctx, was && writeRate(was.rate), writeRate(now.rate)), ` ${ctx.word("heading/an_hour")}`],
    name: store.name, under: said,
  };
}

/** The stores on screen that the card makes, as it lists them. */
export function makes(view: View, card: string): Store[] {
  const real = realStores(view);
  return (view.cards.find((c) => c.card === card)?.gives ?? []).flatMap((g) => real.filter((s) => s.store === g.id));
}

/** The stores it takes from, where the edit changes their rate or they are falling. */
export function takes(ctx: ScreenContext, sides: Sides, card: string): Store[] {
  return realStores(sides.view).filter((s) => {
    if (!s.now || !s.split.some((c) => c.consumer === card) || makes(sides.view, card).includes(s)) return false;
    const { now, was } = both(ctx, sides, s);
    return now.rate < 0 || was !== null && now.rate !== was.rate;
  });
}

/** Each skill the card raises, at its next level and when that lands. */
export function skillsOf(ctx: ScreenContext, sides: Sides, card: string): Line[] {
  const { view, was, after } = sides;
  const to = after ?? (was === "view" ? null : was);
  if (!to) return [];
  return view.skills.filter((k) => k.raised_by.includes(card)).flatMap((k) => to.skill_levels.filter((s) => s.skill === k.skill))
    .map((s) => ({ left: [`${s.name} ${ctx.word("level", { n: String(s.level) })}`], right: levelLands(ctx, sides, to, s) }));
}

/** When the level lands as it was and as it will be (SC40). Before the mix as saved has been foretold, only a time within the look's
 * reach stands for how it was: past it that goes by the starting rates, which isn't how the edit's is worked out. */
function levelLands(ctx: ScreenContext, { was, pending }: Sides, to: Preview, s: Preview["skill_levels"][number]): (Node | string)[] {
  const before = was === "view" ? (s.now_at !== null && s.now_at <= to.until_at ? { at: s.now_at, by: to } : null)
    : was && { at: was.skill_levels.find((w) => w.skill === s.skill)?.then_at, by: was };
  const from = before && before.at !== undefined ? { at: before.at, said: landsIn(ctx, before.at, before.by, span) } : null;
  if (pending) return soon(ctx, from && from.at !== null ? from.said : null);
  const said = landsIn(ctx, s.then_at, to, span);
  if (said === null) return [];
  if (from && from.at !== null && s.then_at !== null) return times(ctx, "goal_in", from.said, said);
  const old = from && from.said !== null ? inSaid(ctx, from.at, from.said) : null;
  return [change(ctx, old, inSaid(ctx, s.then_at, said))];
}

/** The stores it makes that the town has never had, each by its name and what an hour of the job puts there, or else a round (SC80). */
export function unhad(ctx: ScreenContext, view: View, card: string): Line[] {
  const job = view.cards.find((c) => c.card === card);
  return (job?.gives ?? []).filter((g) => !view.stores.some((s) => s.store === g.id)).map((g) => {
    const hourly = job!.hour?.makes.find((m) => m.store === g.id)?.units, round = job!.makes.find((m) => m.store === g.id)?.units;
    const right = hourly !== undefined && !underWritten(hourly) ? [ctx.word("per_hour", { n: `+${itemsRate(hourly)}` })]
      : round !== undefined ? [change(ctx, itemsHeld(0), itemsHeld(round))] : [];
    return { left: [g.name], right, name: g.name, under: [] };
  });
}
