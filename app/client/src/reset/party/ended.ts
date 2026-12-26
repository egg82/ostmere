// How a job ended, in one line on its card: which outcome came, who was hurt and for how long (SC31). A job whose card has gone has a
// line of its own, on the card's tile, which goes as a card that is over does (SC22). What it said is in the strip (frame/strip.ts) and
// the chronicle.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import { span } from "../shell/clock";
import type { Press } from "../work/press";
import type { ScreenContext, View } from "../shell/screen";

type Ended = Wire["Ended"];

/** The jobs that ended with something to tell. One that a tap finished has had its scene, and nothing more. */
export const told = (view: View): Ended[] => view.ended.filter((e) => e.result !== null || e.lines.length + e.hurts.length > 0);

/** The last outcome, and everybody hurt. Empty: there is neither. */
export function resultOf(ctx: ScreenContext, ends: readonly Ended[]): HTMLElement[] {
  const last = ends.filter((e) => e.result !== null).at(-1);
  const hurts = new Map(ends.flatMap((e) => e.hurts.map((h) => [h.person, h] as const)));
  return [...(last ? [el("span", "ended-as", last.result!.name)] : []), ...Array.from(hurts.values(), (h) => {
    const one = el("span", "hurt-one");
    one.append(el("span", "person-name", h.name));
    if (h.bed_until > ctx.now()) one.append(" ", el("span", "hurt-until", ctx.word("hurt", { t: span(h.bed_until - ctx.now()) })));
    return one;
  })].flatMap((n) => [n, " "] as HTMLElement[]);
}

/** A line that came as the player watched stands this long at the least, whatever is pressed. SC22's own bound holds for the wait
 *  after it. */
const WATCHED_MS = 8000;

/** The cards that have a place on the open page. */
interface Places { has(card: string): boolean; drop(card: string): void }

/** The lines of the jobs that ended and took their card with them (801). Each stands where its row stood. One that ended before the
 *  page was opened has no place to keep, and stands until it is left. */
export class GoneLines {
  /** Since when each has stood where it could be seen. */
  private readonly since = new Map<string, number>();
  /** Those drawn last, by card. */
  private readonly drawn = new Map<string, { key: string; at: number }>();
  /** The story's time as the page was opened. */
  private opened: number | null = null;
  /** Milliseconds until the next of them goes. */
  due = Infinity;

  /** `cleared`: those that have gone, which outlasts the page. */
  constructor(private readonly press: Press, private readonly cleared: Set<string>) {}

  /** The page is come back to: what ended meanwhile is as what ended before it was opened. */
  forget(): void { this.since.clear(); this.opened = null; }

  /** The page is left: what could be seen has been read. */
  leave(): void {
    for (const key of this.since.keys()) this.cleared.add(key);
    this.drawn.clear();
    this.forget();
  }

  /** Comes before each draw. */
  look(ctx: ScreenContext): void {
    this.due = Infinity;
    if (document.visibilityState !== "hidden") this.opened ??= ctx.now();
  }

  /** The card has a line that still stands: it has no row until that has gone. */
  holds(card: string): boolean {
    const line = this.drawn.get(card);
    return line !== undefined && this.stands(line);
  }

  /** The lines that stand, by card. A card whose line has gone, and which the server has no more, gives up its place. */
  draw(ctx: ScreenContext, view: View, places: Places): Map<string, HTMLElement> {
    const gone = told(view).filter((e) => e.card !== null && !e.left_undone
      && (this.drawn.has(e.card) || !view.cards.some((c) => c.card === e.card && (c.group !== null || places.has(c.card)))));
    const was = Array.from(this.drawn.keys());
    this.drawn.clear();
    const lines = new Map(Array.from(new Set(gone.map((e) => e.card!))).flatMap((card) => {
      const ends = gone.filter((e) => e.card === card), at = ends.at(-1)!.at;
      const stood = { key: `${card} ${at}`, at };
      if (!this.stands(stood)) return [];
      this.drawn.set(card, stood);
      return [[card, line(ctx, ends)] as const];
    }));
    for (const card of was) if (!lines.has(card) && !view.cards.some((c) => c.card === card)) places.drop(card);
    return lines;
  }

  private stands({ key, at }: { key: string; at: number }): boolean {
    if (this.cleared.has(key)) return false;
    if (document.visibilityState === "hidden") return true;
    const now = this.press.now(), since = this.since.get(key) ?? now;
    this.since.set(key, since);
    if (at <= this.opened!) return true;
    const wait = Math.max(since + WATCHED_MS - now, this.press.wait(since + WATCHED_MS));
    if (wait <= 0) this.cleared.add(key);
    else this.due = Math.min(this.due, wait);
    return wait > 0;
  }
}

/** The card's tile, dimmed, with nothing to press. */
function line(ctx: ScreenContext, ends: readonly Ended[]): HTMLElement {
  const row = el("li", "work-card unready marked gone-card"), tile = el("div", "card-tap");
  const head = el("span", "card-head"), facts = el("span", "card-facts"), result = el("span", "card-result");
  head.append(el("h3", "gone-name card-title", ends.at(-1)!.name!));
  result.append(...resultOf(ctx, ends));
  facts.append(result);
  tile.append(head, facts);
  row.append(tile, el("span", "new-dot"));
  return row;
}
