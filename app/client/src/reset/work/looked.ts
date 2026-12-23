// What is new on the page this visit. A mark stays until the player leaves the page, so nothing moves while they read; the
// server is told of a card when it is opened, and of every other card that was on screen when the player leaves.
import type { ScreenContext } from "../shell/screen";
import type { Card } from "./facts";

export type Change = Card["changes"][number];

export class Looked {
  private readonly marks = new Map<string, Set<Change>>();
  private readonly seen = new Set<string>();
  private readonly told = new Set<string>();
  private from: Card[] | null = null;
  private readonly watch: IntersectionObserver;

  constructor(private readonly ctx: ScreenContext) {
    this.watch = new IntersectionObserver((entries) => {
      for (const e of entries) if (e.isIntersecting) this.seen.add((e.target as HTMLElement).dataset["card"] ?? "");
    }, { threshold: 1 });
  }

  /** Every change since the player last left the page. A card that changes again is news again. */
  take(cards: Card[]): void {
    if (cards === this.from) return;   // drawn again, not sent again
    this.from = cards;
    for (const card of cards) {
      const had = this.marks.get(card.card) ?? new Set<Change>();
      if (card.changes.some((c) => !had.has(c))) { this.told.delete(card.card); this.seen.delete(card.card); }
      for (const c of card.changes) had.add(c);
      if (had.size > 0) this.marks.set(card.card, had);
    }
  }

  of(card: string): ReadonlySet<Change> {
    return this.marks.get(card) ?? new Set();
  }

  /** How many of the cards there are now are still to be looked at. */
  get fresh(): number {
    return (this.from ?? []).filter((c) => this.marks.has(c.card) && !this.told.has(c.card)).length;
  }

  /** `top` is what has to be on screen, whole, for the card to have been seen. */
  follow(top: HTMLElement): void { this.watch.observe(top); }
  drop(top: HTMLElement): void { this.watch.unobserve(top); }

  opened(card: string): void { this.tell([card]); }

  /** The page is out of sight: what was seen is reported. */
  hidden(): void { this.tell(Array.from(this.seen)); }

  /** The player went to another page: the next time they look, only later news is marked. */
  left(): void {
    this.hidden();
    for (const card of this.told) this.marks.delete(card);
    this.seen.clear();
  }

  private tell(cards: string[]): void {
    const news = cards.filter((c) => this.marks.has(c) && !this.told.has(c));
    if (news.length === 0) return;
    for (const c of news) this.told.add(c);
    // one that doesn't arrive leaves the mark up for the next visit, and it is told again then
    this.ctx.actions.look({ card_ids: news }).catch(() => { for (const c of news) this.told.delete(c); });
  }
}
