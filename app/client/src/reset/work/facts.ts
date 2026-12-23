// What a card says of itself, from the view alone. Nothing here touches the page.
import type { Wire } from "../../api/reset";
import { itemsHeld, itemsNeeded, itemsRate, nameFor } from "../shell/amounts";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";

export type Card = Wire["Card"];
type Full = Wire["Waste"];
const HOUR = 3600;

/** One of a closed card's facts, and the shape drawn before it. */
export interface Fact { text: string; shape: "going" | "waiting" | "full" | "open" }

/** "6 red paint", with the store's name as the server has it. */
export const amount = (a: Wire["Amount"]): string => {
  const n = itemsNeeded(a.units);
  return `${n} ${nameFor(a, n)}`;
};

export const needed = (card: Card): Wire["Amount"][] => card.price.map((p) => ({ store: p.store, name: p.name, one: p.one, units: p.need_units }));

/** How much is missing, all of it where nobody has counted. */
export const shortBy = (p: Wire["Price"]): number => Math.max(0, p.need_units - (p.have_units ?? 0));

/** The price in one line. `most` leaves out the rest and says how many it left. */
export function priceText(price: Wire["Amount"][], most = price.length): string {
  const more = price.length - most;
  return price.slice(0, most).map(amount).join(", ") + (more > 0 ? ` +${more}` : "");
}

/** What a full store wastes on this card, over everybody whose day has it. */
export function fullOf(view: View, card: string): Full[] {
  const by = new Map<string, Full>();
  for (const f of view.days.flatMap((d) => d.full).filter((w) => w.card === card)) {
    by.set(f.store, { ...f, wasted: f.wasted + (by.get(f.store)?.wasted ?? 0) });
  }
  return Array.from(by.values());
}

/** How fast a full store wastes it. */
export function wastedText(ctx: ScreenContext, waste: Full): string {
  const n = itemsRate(waste.wasted * HOUR);
  return ctx.word("wasted", { n, item: nameFor(waste, n) });
}

/** Everybody whose running mix has the card, by itself or inside another mix. */
export function workersOf(view: View, card: string): Wire["Thing"][] {
  const has = (id: string | null, seen: string[]): boolean => {
    if (id === null || seen.includes(id)) return false;
    return view.mixes.some((m) => m.mix === id && m.parts.some((p) => (p.kind === "card" ? p.card === card : p.kind === "mix" && has(p.mix, [...seen, id]))));
  };
  return view.days.filter((d) => has(d.running, [])).map((d) => ({ id: d.owner, name: d.name }));
}

/** The player's hands on this card, once: where they have got to. Null: they aren't on it. */
export function runOf(view: View, card: Card): { work: number; done_work: number } | null {
  const row = view.queued_on === null ? undefined : view.queued[view.queued_on];
  return row?.kind === "run" && row.card === card.card ? row : null;
}

/** The player's mix has the hands on this line, so a Start would do the same once more. */
export const mixOn = (card: Card): boolean => card.queue_as === "run" && card.done_work !== null;

/** When what is under way on it ends, on the story's clock. */
export function endsOf(view: View, card: Card): number | null {
  const run = runOf(view, card);
  return run ? view.at + run.work - run.done_work : card.ready_at;
}

/** Under a minute the seconds stand alone: they are counted, not guessed. */
export const leftText = (ctx: ScreenContext, seconds: number): string => (seconds < 60 ? span(seconds) : ctx.word("ready_in", { t: span(seconds) }));

/** When it ends or its people are back: the later news first, since a job that is out ends when they are back. */
export function whenText(ctx: ScreenContext, card: Card): string | null {
  if (card.nobody_on) return ctx.word("nobody_on");
  if (card.back_at !== null) return ctx.word("out_until", { t: span(card.back_at - ctx.now()) });
  if (card.ready_at !== null) return leftText(ctx, card.ready_at - ctx.now());
  return null;
}

/** Whether it is under way, for a card whose group says only that it is news. */
export const going = (view: View, card: Card): boolean =>
  card.group === "under_way" || card.ready_at !== null || card.back_at !== null || card.out.length > 0 || runOf(view, card) !== null || workersOf(view, card.card).length > 0;

/** Something else has the hands, for a card of the opening that is short of nothing: it can't be started yet, though it could be soon. */
export const held = (view: View, card: Card): boolean =>
  view.opened !== null && card.blocked !== null && [card.blocked.short, card.blocked.unmet, card.blocked.waits_for].every((x) => x.length === 0) && !going(view, card);

/** In the opening today's row, the need and what there is of it; after it what is missing, one of a thing in its singular. */
function shortText(ctx: ScreenContext, view: View, p: Wire["Price"]): string {
  if (view.opened !== null) return ctx.word("wait/store", { store: p.name, n: itemsNeeded(p.need_units) }) + (p.have_units === null ? "" : ctx.word("wait/have", { have: itemsHeld(p.have_units) }));
  const n = itemsNeeded(shortBy(p));
  return ctx.word("waiting_for", { n, what: nameFor(p, n) });
}

/** The one thing a closed card says beyond its name and place (SC23). A full store goes before the rest: it is waste (SC43). */
export function factOf(ctx: ScreenContext, view: View, card: Card): Fact {
  const full = fullOf(view, card.card)[0];
  if (full) return { text: ctx.word("store_full", { item: full.name }), shape: "full" };
  const run = runOf(view, card);
  if (run) return { text: leftText(ctx, view.at + run.work - run.done_work - ctx.now()), shape: "going" };
  const moving = going(view, card);
  const state = (): Fact => (moving ? { text: ctx.word("heading/under_way"), shape: "going" } : held(view, card) && card.work > 0 ? { text: span(card.work), shape: "open" } : { text: ctx.word("heading/could_start"), shape: "open" });
  switch (card.matters) {
    case "time_left": {
      const when = whenText(ctx, card);
      return when === null ? state() : { text: when, shape: "going" };
    }
    case "short": {
      const short = card.price.find((p) => shortBy(p) > 0);
      return short ? { text: shortText(ctx, view, short), shape: "waiting" } : state();
    }
    case "price": {
      const cost = card.price.length === 0 ? ctx.word("answer_free") : `${ctx.word("answer_cost")} ${priceText(needed(card), 2)}`;
      return { text: cost, shape: moving ? "going" : "open" };
    }
    case "need": return card.unmet_need === null ? state() : { text: card.unmet_need, shape: "waiting" };
    case "count": return card.count === null ? state() : { text: card.count, shape: moving ? "going" : "open" };
    case "nothing": return state();
  }
}
