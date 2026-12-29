// What stays of the Book while the page is open, however often its screen is made again: the words the server sent, the pages
// shown since, and where the player is in it. Its words are a request of their own (BookShown), made again only when
// View.book.revision moves.
import type { Wire } from "../../api/reset";
import type { Actions } from "../shell/actions";
import type { View } from "../shell/screen";

export type Chapter = Wire["Chapter"];
export type BookPage = Wire["BookPage"];
export type Part = Chapter["part"];
type Said = Wire["DayShown"]["said"];

export class Kept {
  book: Wire["BookShown"] | null = null;
  /** The part that is up, and the page that is open over it. */
  part: Part | null = null;
  page: string | null = null;
  /** Which page of that day is open in the journal's spread: the one with these words, or its last. Null: its first. */
  cutAt: { readonly block: number; readonly from: number } | "end" | null = null;
  /** The page asked for before the words came, and whether a link asked. */
  wanted: { id: string; linked: boolean } | null = null;
  /** The page a link led to, whose Back leaves the Book. */
  linked: string | null = null;
  /** How far down the list was when the page was opened from it. */
  listAt = 0;
  /** How far down the open page stands, which a page that has been away has lost. */
  pageAt = 0;
  /** The day whose lines are open on a person's page, and that page. */
  said: { of: string; day: string } | null = null;
  lost = false;
  /** The chronicle's lines by day, as last answered, and the days whose last asking got no answer. */
  readonly days = new Map<string, Said>();
  readonly daysLost = new Set<string>();
  /** The chronicle's oldest day on the page, and how far down it stands. Null: the newest day, and at its end. */
  from: string | null = null;
  at: number | null = null;
  /** The day pressed or stepped to, which stays marked until the reader scrolls. */
  marked: string | null = null;
  /** A phone has the sheet of days up in the chronicle's place. */
  sheet = false;
  /** The newest day on the chronicle's page, after a link to a day long past. Null: the newest there is. */
  to: string | null = null;
  /** The chronicle is to be brought into view once the words are here. */
  goes = false;
  private readonly turns = new Map<string, number>();
  private readonly shown = new Set<string>();
  /** The days asked for after they were over, which get no more lines. */
  private readonly whole = new Set<string>();
  private revision = "";
  private asked: string | null = null;
  private waiting: Promise<void> | null = null;

  constructor(private readonly actions: Actions) {}

  /** Where the player is in it, to be put back. */
  keep(): () => void {
    const { part, page, cutAt, listAt, pageAt, said, linked, from, at, to } = this;
    return () => { Object.assign(this, { part, page, cutAt, listAt, pageAt, said, linked, from, at, to, wanted: null }); };
  }

  /** The pages not yet shown, in the Book's order. */
  unread(view: View): string[] {
    if (view.book.revision !== this.revision) {
      // a page that has changed is new again
      this.revision = view.book.revision;
      this.shown.clear();
    }
    return view.book.new_page_ids.filter((id) => !this.shown.has(id));
  }

  /** The page is on screen. The server is told once; one that doesn't arrive is new again. */
  read(view: View, page: string): void {
    if (!this.unread(view).includes(page)) return;
    this.shown.add(page);
    this.actions.look({ page_ids: [page] }).catch(() => { this.shown.delete(page); });
  }

  /** Asks for the words if the ones held aren't this view's. Settles when the request that is out does; null: none is. */
  fetch(view: View): Promise<void> | null {
    const revision = view.book.revision;
    if (this.book?.revision === revision) return null;
    if (this.asked !== revision) {
      this.asked = revision;
      this.lost = false;
      this.waiting = this.actions.book().then(
        (got) => { this.book = got; this.waiting = null; },
        () => { this.asked = null; this.lost = true; this.waiting = null; },
      );
    }
    return this.waiting;
  }

  /** Asks for a day's lines. Of two askings that are out, the later one's answer stands. */
  fetchDay(page: string): Promise<void> {
    const turn = (this.turns.get(page) ?? 0) + 1;
    this.turns.set(page, turn);
    this.daysLost.delete(page);
    const over = page !== this.today();
    return this.actions.day(page).then(
      (lines) => {
        if (this.turns.get(page) !== turn) return;
        this.days.set(page, lines);
        if (over) this.whole.add(page);
      },
      () => { if (this.turns.get(page) === turn) this.daysLost.add(page); },
    );
  }

  /** Whether all that was said on this day is here. */
  isWhole(page: string): boolean {
    return this.whole.has(page);
  }

  /** To the chronicle, at its end. */
  toNewest(): void {
    this.part = "happened";
    this.page = null;
    this.at = null;
    this.marked = null;
    this.sheet = false;
    if (this.to !== null) this.from = this.to = null;
  }

  /** To the chronicle, at the start of a day. The days on either side come as the reader nears them. */
  toDay(page: string): void {
    this.part = "happened";
    this.page = this.linked = null;
    this.from = this.marked = page;
    this.sheet = false;
    this.to = page === this.today() ? null : page;
    this.at = 0;
    this.goes = true;
  }

  /** The newest day that has a page: the one that can still get a line. */
  today(): string | null {
    return this.book?.chapters.find((c) => c.part === "happened")?.pages.at(-1)?.page ?? null;
  }

  /** The part that is up: the one the player was on, or the first that has opened. */
  chapter(): Chapter | null {
    return this.book?.chapters.find((c) => c.part === this.part) ?? this.book?.chapters[0] ?? null;
  }

  /** By a page's id, or by whose page it is. */
  find(id: string): { chapter: Chapter; page: BookPage } | null {
    for (const chapter of this.book?.chapters ?? []) {
      const found = chapter.pages.find((p) => p.page === id || p.person === id);
      if (found) return { chapter, page: found };
    }
    return null;
  }

}

const each = new WeakMap<Actions, Kept>();

export function keptOf(actions: Actions): Kept {
  let kept = each.get(actions);
  if (!kept) each.set(actions, (kept = new Kept(actions)));
  return kept;
}
