// What is new on the page this visit. A mark stays until the player leaves the page, so nothing moves while they read; the
// server is told of a card when it is opened, and of every other card that was on screen when the player leaves.
import type { ScreenContext } from "../shell/screen";
import { everyDay } from "./every/day";
import type { Card } from "./facts";

export type Change = Card["changes"][number];

/** What of a card's changes is news. In the opening its next stage is none, since the player has just done the one before, and the
 *  row counts them. */
export const newsOf = (card: Card, opening: boolean): Change[] => card.changes.filter((c) => !opening || c !== "new_stage");

/** Cards the server has been told of on any page, as the view sent them: no count has them, and the next view says it for itself. */
const toldOf = new WeakSet<Card>();
export const toldAlready = (card: Card): boolean => toldOf.has(card);

export class Looked {
  private readonly marks = new Map<string, Set<Change>>();
  private readonly seen = new Set<string>();
  private readonly told = new Set<string>();
  /** Those told of while an answer that may be from before was still to come. */
  private readonly telling = new Set<string>();
  /** Those opened or started since they changed. */
  private readonly used = new Set<string>();
  /** The everyday jobs that were new as they were opened or started here. */
  private readonly handled = new Set<string>();
  private opening = false;
  private from: Card[] | null = null;
  private readonly watch: IntersectionObserver;

  constructor(private readonly ctx: ScreenContext) {
    this.watch = new IntersectionObserver((entries) => {
      for (const e of entries) if (e.isIntersecting) this.seen.add((e.target as HTMLElement).dataset["card"] ?? "");
    }, { threshold: 1 });
  }

  /** Every change since the player last left the page. A card that changes again is news again. */
  take(cards: Card[], opening: boolean): void {
    if (cards === this.from) return;   // drawn again, not sent again
    this.from = cards;
    this.opening = opening;
    for (const card of cards) {
      const changes = newsOf(card, opening);
      const had = this.marks.get(card.card) ?? new Set<Change>();
      if (changes.some((c) => !had.has(c))) { this.told.delete(card.card); this.used.delete(card.card); this.seen.delete(card.card); }
      for (const c of changes) had.add(c);
      if (had.size > 0) this.marks.set(card.card, had);
    }
  }

  /** The same while the page is closed: what is no longer new in what is sent was looked at elsewhere. */
  takeClosed(cards: Card[], opening: boolean): void {
    if (cards === this.from) return;
    this.marks.clear();
    this.take(cards, opening);
    for (const card of this.telling) if (!this.newJob(card)) this.marks.delete(card);
  }

  /** An everyday job that the player hasn't used: looking at it ends nothing (SC24). */
  unused(card: Card): boolean { return everyDay(card) && card.changes.includes("first_shown") && !this.handled.has(card.card); }
  private newJob(id: string): boolean { return this.from?.some((c) => c.card === id && this.unused(c)) ?? false; }

  of(card: string): ReadonlySet<Change> {
    return this.marks.get(card) ?? new Set();
  }

  /** The changes to mark on it. In the opening a card that was opened or started has none, and stays where it is. */
  marked(card: string): ReadonlySet<Change> {
    return this.opening && this.used.has(card) ? new Set() : this.of(card);
  }

  /** How many of the cards there are now, on the page as `shows` has it, are still to be looked at. */
  fresh(shows: (card: string) => boolean = () => true): number {
    return (this.from ?? []).filter((c) => !everyDay(c) && this.marks.has(c.card) && !this.told.has(c.card) && !toldOf.has(c) && shows(c.card)).length;
  }

  /** `top` is what has to be on screen, whole, for the card to have been seen. */
  follow(top: HTMLElement): void { this.watch.observe(top); }
  drop(top: HTMLElement): void { this.watch.unobserve(top); }

  /** It was opened, or started from its row. */
  opened(card: string): void {
    const unused = this.newJob(card);
    this.used.add(card);
    this.handled.add(card);
    this.tell([card]);
    // one that doesn't arrive leaves the job new, and the next opening tells it again
    if (unused) this.ctx.actions.goingPast({ used_ids: [card] }, () => this.handled.delete(card));
  }

  /** The page is out of sight: what was seen is reported. */
  hidden(): void { this.tell(Array.from(this.seen)); }

  /** The player went to another page: the next time they look, only later news is marked. */
  left(): void {
    this.hidden();
    for (const card of this.told) if (!this.newJob(card)) this.marks.delete(card);
    this.used.clear();
    this.seen.clear();
  }

  private tell(cards: string[]): void {
    const news = cards.filter((c) => this.marks.has(c) && !this.told.has(c));
    if (news.length === 0) return;
    for (const c of news) { this.told.add(c); this.telling.add(c); }
    const sent = (this.from ?? []).filter((c) => news.includes(c.card));
    for (const c of sent) toldOf.add(c);
    // one that doesn't arrive leaves the mark up for the next visit, and it is told again then
    const { actions } = this.ctx;
    actions.look({ card_ids: news }).catch(() => { for (const c of news) this.told.delete(c); for (const c of sent) toldOf.delete(c); })
      .then(() => actions.answered()).then(() => { for (const c of news) this.telling.delete(c); });
  }
}
