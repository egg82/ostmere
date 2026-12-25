// What a job of the mix does, as the lines of its row: its stores, then the skill it raises, each as it was and as it will be.
import type { Wire } from "../../api/reset";
import { rateWriter } from "../head/rates";
import { itemsRate } from "../shell/amounts";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import { realStores } from "../shell/parts";
import { el } from "../../ui/dom";
import { until, type Until } from "./facts";

type Preview = Wire["Preview"];
type Store = View["stores"][number];
/** How things stood before the edit: today's view, what the server foretold of the mix as saved, or nothing for a mix not saved yet. */
export type Was = Preview | "view" | null;
export interface Sides { view: View; owner: string; was: Was; after: Preview | null }
export interface Line { left: Node[]; right: Node[] }

const HOUR = 3600;
type Word = Parameters<ScreenContext["word"]>[0];
const GAP = "\u0001";
const text = (t: string): Node => document.createTextNode(t);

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
export function around(ctx: ScreenContext, word: Word, gaps: Record<string, string>, inside: Node): Node[] {
  const [head = "", tail = ""] = ctx.word(word, gaps).split(GAP);
  return [text(head), inside, text(tail)];
}

/** Two times, with the unit said once where they share it. */
export function times(ctx: ScreenContext, word: Word, was: number | null, now: number): Node[] {
  const to = span(now), from = was === null ? null : span(was);
  const unit = to.slice(to.indexOf(" "));
  return around(ctx, word, { d: GAP }, change(ctx, from !== null && from !== to && from.endsWith(unit) ? from.slice(0, -unit.length) : from, to));
}

function untilNodes(ctx: ScreenContext, was: Until | null, now: Until): Node[] {
  if (now.d === undefined) return now.word === "" ? [] : [el("b", "", ctx.word(now.word))];
  return times(ctx, now.word as Word, was && was.word === now.word ? was.d ?? null : null, now.d);
}

const foretold = (p: Preview | null | "view", store: string): Wire["StoreAfter"] | undefined => (p === "view" || p === null ? undefined : p.stores_after.find((s) => s.store === store));

/** The store on one side of the edit. */
export function side(ctx: ScreenContext, store: Store, p: Was): { rate: number; until: Until } {
  const then = foretold(p, store.store);
  const as = then ?? { rate: store.now!.rate, fills_at: store.fills_at, empties_at: store.empties_at, untimed: store.untimed };
  return { rate: as.rate, until: until(ctx, store, as, then ? (p as Preview).until_at : ctx.now()) };
}

export function wasteIn({ view, owner }: Sides, p: Was, card: string): Wire["Waste"] | null {
  if (p === null) return null;
  const full = p === "view" ? view.days.find((d) => d.owner === owner)?.full : p.rows_full.find((r) => r.owner === owner)?.full;
  return full?.find((w) => w.card === card) ?? null;
}

const fullMark = (ctx: ScreenContext): Node => el("span", "tile-mark full", ctx.word("full"));

/** One store: its name and when it is full or out, or that it is full with what goes to waste; and its rate. `short`: a closed row says no waste. */
export function storeLine(ctx: ScreenContext, sides: Sides, store: Store, card: string | null, short: boolean): Line {
  if (!store.now) return { left: [text(`${store.name}, ${ctx.word("not_counted")}`)], right: [] };
  const after = sides.after ?? sides.was;
  const waste = card === null ? null : wasteIn(sides, after, card);
  if (waste && waste.store === store.store) {
    const before = wasteIn(sides, sides.was, card!);
    const per = (w: Wire["Waste"]): string => itemsRate(w.wasted * HOUR);
    const wasted = short ? [] : around(ctx, "wasted", { n: GAP, item: "" }, change(ctx, before && per(before), per(waste))).map((n) => (n.nodeType === 3 ? text(n.textContent!.replace("  ", " ")) : n));
    return { left: [text(`${store.name} `), fullMark(ctx)], right: wasted };
  }
  const now = side(ctx, store, after), was = sides.was === null ? null : side(ctx, store, sides.was);
  const full = now.until.word === "full";
  const said = full ? [fullMark(ctx)] : untilNodes(ctx, was?.until ?? null, now.until);
  const hourly = rateWriter(store, now.rate);
  return {
    left: [text(said.length > 0 && !full ? `${store.name}, ` : `${store.name} `), ...said],
    right: short && full ? [] : [change(ctx, was && hourly(was.rate), hourly(now.rate)), text(` ${ctx.word("heading/an_hour")}`)],
  };
}

/** The stores on screen that the card makes, as it lists them. */
export function makes(view: View, card: string): Store[] {
  const real = realStores(view);
  return (view.cards.find((c) => c.card === card)?.gives ?? []).flatMap((id) => real.filter((s) => s.store === id));
}

/** The stores it takes from, where the edit changes their rate or they are falling. */
export function takes(ctx: ScreenContext, sides: Sides, card: string): Store[] {
  return realStores(sides.view).filter((s) => {
    if (!s.now || !s.split.some((c) => c.consumer === card) || makes(sides.view, card).includes(s)) return false;
    const now = side(ctx, s, sides.after ?? sides.was);
    return now.rate < 0 || sides.was !== null && now.rate !== side(ctx, s, sides.was).rate;
  });
}

const hence = (ctx: ScreenContext, at: number): number => at - ctx.now();

/** Each skill the card raises, at its next level and when that lands. */
export function skillsOf(ctx: ScreenContext, sides: Sides, card: string): Line[] {
  const { view, was, after } = sides;
  const to = after ?? (was === "view" ? null : was);
  if (!to) return [];
  return view.skills.filter((k) => k.raised_by.includes(card)).flatMap((k) => to.skill_levels.filter((s) => s.skill === k.skill)).map((s) => {
    const before = was === "view" ? s.now_at : was?.skill_levels.find((w) => w.skill === s.skill)?.then_at ?? null;
    const right = s.then_at === null ? [el("b", "", ctx.word("goal_never"))] : times(ctx, "goal_in", before === null ? null : hence(ctx, before), hence(ctx, s.then_at));
    return { left: [text(`${s.name} ${ctx.word("level", { n: String(s.level) })}`)], right };
  });
}
