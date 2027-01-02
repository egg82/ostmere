// What a card says of itself, from the view alone. Nothing here touches the page.
import type { Wire } from "../../api/reset";
import { itemsNeeded, itemsRate, nameFor } from "../shell/amounts";
import { counted, lasting, span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";

export type Card = Wire["Card"];
/** What the player's hands can be on: a card, or the hours that an answer costs, which are a row of Next and no tile (SC81). */
export type Job = Pick<Card, "card" | "name" | "group" | "queue_as" | "hour" | "fill" | "no_room" | "progress" | "steps" | "ready_at" | "step_ends_at" | "back_at" | "nobody_on" | "all_day">;
type Full = Wire["Waste"];
const HOUR = 3600;

const listed = new WeakMap<Card[], Card[]>();
/** The view as Tasks has it: nothing of a job that is somebody else's. The same cards sent give the same list. */
export function tasksOf(view: View): View {
  let cards = listed.get(view.cards);
  if (!cards) listed.set(view.cards, cards = view.cards.filter((c) => c.theirs === null));
  const not = new Set(view.cards.filter((c) => !cards.includes(c)).map((c) => c.card));
  return { ...view, cards, ended: view.ended.filter((e) => e.card === null || !not.has(e.card)) };
}

/** The jobs of others that wait for the player, for Town (SC72). */
export const othersWaiting = (view: View): Card[] => view.cards.filter((c) => view.others_jobs.includes(c.card));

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

/** A price in work: under a tenth of an hour as a length of time, and from there in hours to one place. */
export function workText(ctx: ScreenContext, work: number): string {
  if (work < 360) return lasting(work);
  const hours = Math.round(work / 360) / 10;
  return `${hours} ${ctx.word(hours === 1 ? "hours" : "many/hours")}`;
}

/** What full stores waste, each person's work once: a crew of several or a town mix says again what its people's days hold. */
export const wastes = (view: View): Full[] => view.days.filter((d) => d.kind === "person" || d.person !== null).flatMap((d) => d.full);

/** What a full store wastes on this card, over everybody whose day has it. */
export function fullOf(view: View, card: string): Full[] {
  const by = new Map<string, Full>();
  for (const f of wastes(view).filter((w) => w.card === card)) {
    by.set(f.store, { ...f, wasted: f.wasted + (by.get(f.store)?.wasted ?? 0) });
  }
  return Array.from(by.values());
}

/** The full store that the hands' row says, however many there are: the first in the order of the mix that runs (SC43). */
export function firstFull(view: View): Full | undefined {
  const parts = view.mixes.find((m) => m.mix === view.days[0]?.running)?.parts ?? [];
  const at = (f: Full): number => {
    const n = parts.findIndex((p) => p.kind === "card" && p.card === f.card);
    return n < 0 ? parts.length : n;
  };
  return wastes(view).sort((a, b) => at(a) - at(b))[0];
}

/** How fast a full store wastes it. */
export function wastedText(ctx: ScreenContext, waste: Full): string {
  const n = itemsRate(waste.wasted * HOUR);
  return ctx.word("wasted", { n, item: nameFor(waste, n) });
}

/** Everybody whose running mix has the card, by itself or inside another mix, and everybody but the player whom a rule has on it. */
export function workersOf(view: View, card: string): Wire["Thing"][] {
  const has = (id: string | null, seen: string[]): boolean => {
    if (id === null || seen.includes(id)) return false;
    return view.mixes.some((m) => m.mix === id && m.parts.some((p) => (p.kind === "card" ? p.card === card : p.kind === "mix" && has(p.mix, [...seen, id]))));
  };
  return view.days.filter((d, i) => has(d.running, []) || i > 0 && d.rule_on !== null && d.job === card).map((d) => ({ id: d.owner, name: d.name }));
}

/** The player's hands on this card, once: where they have got to. Null: they aren't on it. */
export function runOf(view: View, card: Pick<Card, "card">): { work: number; done_work: number } | null {
  const row = view.queued_on === null ? undefined : view.queued[view.queued_on];
  return row?.kind === "run" && row.card === card.card ? row : null;
}

/** The player's own hands are on it, whether a tap, a rule or Next put them there. */
export const handsOn = (view: View, card: Pick<Card, "card">): boolean => view.days[0]?.job === card.card || runOf(view, card) !== null;

/** How much of its bar is done at `now`, of one. */
export const shareDone = (card: Pick<Card, "progress">, now: number): number =>
  card.progress ? Math.min(1, (card.progress.done_ms + card.progress.gain_ms * Math.max(0, now - card.progress.since)) / card.progress.whole_ms) : 0;

/** When its bar is full at the pace of now. Null: it has none, or it stands. */
export const barEnds = ({ progress: bar }: Pick<Card, "progress">): number | null => (bar && bar.gain_ms > 0 ? bar.since + Math.ceil((bar.whole_ms - bar.done_ms) / bar.gain_ms) : null);

/** When what is under way on it ends, on the story's clock. */
/** A job that is laid a load at a time (SC24), and whether one lies there now. Nobody's hands are on it, and Next takes none. */
export const byLoad = (card: Pick<Card, "queue_as">): boolean => card.queue_as === "load";
export const lies = (card: Card): boolean => byLoad(card) && card.fill !== null;

export const endsOf = (card: Pick<Card, "ready_at" | "progress">): number | null => card.ready_at ?? barEnds(card);

/** Under a minute the seconds stand alone: they are counted, not guessed. */
export const leftText = (ctx: ScreenContext, seconds: number): string => (seconds < 60 ? span(seconds) : ctx.word("ready_in", { t: counted(seconds) }));

/** When it ends or its people are back: the later news first, since a job that is out ends when they are back. */
export function whenText(ctx: ScreenContext, card: Job): string | null {
  if (card.nobody_on) return ctx.word("nobody_on");
  if (card.back_at !== null) return ctx.word("out_until", { t: counted(card.back_at - ctx.now()) });
  if (card.ready_at !== null) return leftText(ctx, card.ready_at - ctx.now());
  return null;
}

/** How long the step that the hands are on has yet, the time alone. Null: they are on no step. */
export const stepLeft = (ctx: ScreenContext, card: Job): string | null => (card.step_ends_at === null ? null : counted(card.step_ends_at - ctx.now()));

/** As `whenText`, but the time to the end of the step, else of the job, without "About": the head and the strip count it, as the tile does (SC23). */
export function handsText(ctx: ScreenContext, card: Job): string {
  const end = card.ready_at !== null && card.back_at === null && !card.nobody_on ? stepLeft(ctx, card) ?? counted(card.ready_at - ctx.now()) : null;
  return end === null ? whenText(ctx, card) ?? "" : ctx.word("hands_left", { t: end });
}

/** The job that the player's own hands are on. */
export const inHand = (view: View): Card | undefined => view.cards.find((c) => c.card === view.days[0]?.job) ?? view.cards.find((c) => runOf(view, c));

/** It needs the player, who is out on a job: the top of Tasks has said so (SC86). Away with no job, the card says it. */
export const toldAbove = (view: View, card: Card): boolean => card.needs_home && view.away_on !== null;

/** The job that has the player's whole day, the one they are out on among them (SC78, SC86): the mix comes after it. */
export const dayJob = (view: View): Card | undefined =>
  view.cards.find((c) => c.card === view.away_on) ?? view.cards.find((c) => c.card === view.days[0]?.job && c.all_day);

/** An answer's hours while a step of them has the hands. Their time is the step's. */
export function hoursOn(view: View): Job | undefined {
  const row = view.queued_on === null ? undefined : view.queued[view.queued_on];
  if (row?.kind !== "hours") return undefined;
  const { name, progress, steps, step_ends_at } = row;
  return { card: "", name, group: "under_way", queue_as: null, hour: null, fill: null, no_room: false, progress, steps, ready_at: step_ends_at, step_ends_at, back_at: null, nobody_on: false, all_day: false };
}

/** The one job that has the player's hands, whoever put them on it. None while a mix has them, a mix of one job too. */
export const hasHands = (view: View): Job | undefined => dayJob(view) ?? inHand(view) ?? hoursOn(view);

/** The job that a day's mix comes after: the one in hand, or the one the player is out on. */
export const holding = (view: View, day: View["days"][number]): string | null => (day === view.days[0] ? view.away_on ?? hoursOn(view)?.card ?? null : null) ?? day.job;

/** Work is being done on it now. A job in the running mix may wait. */
export const worked = (view: View, card: Card): boolean => card.ready_at !== null || card.back_at !== null || card.out.length > 0 || handsOn(view, card);

/** A line with no bar is being done: every store that it takes holds something, and the player's own hands are on it, or a mix's that runs while there is room. */
export const atHour = (view: View, card: Pick<Card, "card" | "hour" | "no_room">): boolean => card.hour !== null
  && card.hour.price.every((p) => (p.have_units ?? 0) > 0) && (handsOn(view, card) || (!card.no_room && workersOf(view, card.card).length > 0));

/** It is begun and not done, whether or not anybody is on it now. */
export const underWay = (view: View, card: Card): boolean => card.nobody_on || card.group === "under_way" || worked(view, card);

/** Something of it has been done, or is being done. */
export const begun = (view: View, card: Card): boolean => underWay(view, card) || card.progress !== null || card.stages.some((s) => s.done);

/** It is under way, or is in a mix that runs. */
export const going = (view: View, card: Card): boolean => underWay(view, card) || workersOf(view, card.card).length > 0;

/** Something else has the hands, for a card that is short of nothing: it can't be started yet, though it could be soon. */
export const held = (view: View, card: Card): boolean =>
  card.blocked !== null && [card.blocked.short, card.blocked.unmet, card.blocked.waits_for].every((x) => x.length === 0)
  // after the opening the mix's round and what others do is none that a tap goes on with
  && !(view.opened === null ? handsOn(view, card) : worked(view, card));

/** It opens with the question of its share, and no tap starts it. Where a tap has the player's hands, now or in its turn in Next, the keys stay in the opened card (869). */
export const onlyShares = (card: Card): boolean => card.share_ask && card.one_tap !== "start" && !card.may_queue;

/** Begun, with no share in the player's mix (765). */
export const unworked = (card: Card): boolean => card.share_ask && card.nobody_on;
