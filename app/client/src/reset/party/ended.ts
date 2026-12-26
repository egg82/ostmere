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

/** A line stands this long at the least, however long ago the last press was. */
const STANDS_MS = 1500;

/** The lines of the jobs that ended and took their card with them. */
export class GoneLines {
  /** Since when each has stood where it could be seen. */
  private readonly since = new Map<string, number>();
  /** Milliseconds until the next of them goes. */
  due = Infinity;

  /** `cleared`: those that have gone, which outlasts the page. */
  constructor(private readonly press: Press, private readonly cleared: Set<string>) {}

  /** The page is left: what still stood has its whole time again. */
  forget(): void { this.since.clear(); }

  /** `view.ended`: of jobs with no card on the page. */
  draw(ctx: ScreenContext, view: View): HTMLElement[] {
    this.due = Infinity;
    const gone = told(view).filter((e) => e.card !== null && !e.left_undone && !view.cards.some((c) => c.card === e.card && c.group !== null));
    return Array.from(new Set(gone.map((e) => e.card))).flatMap((card) => {
      const ends = gone.filter((e) => e.card === card);
      const key = `${card} ${ends.at(-1)!.at}`;
      return this.stands(key) ? [line(ctx, ends)] : [];
    });
  }

  private stands(key: string): boolean {
    if (this.cleared.has(key)) return false;
    if (document.visibilityState === "hidden") return true;
    const now = this.press.now(), since = this.since.get(key) ?? now;
    this.since.set(key, since);
    const wait = Math.max(this.press.wait(since), since + STANDS_MS - now);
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
