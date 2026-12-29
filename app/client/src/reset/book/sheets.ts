// The journal as the pages its spread turns (SC73): each day cut where a page is full (pages.ts), by the height of each
// page tried out of sight at the spread's own width. One page wide, a day is one page.
import { el } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import type { BookPage, Kept } from "./kept";
import { leaf, leafKey, sentencesOf, type Sheet } from "./leaf";
import { cut, type Span } from "./pages";

export interface PageOfDay {
  readonly page: BookPage;
  /** Null: the whole day. */
  readonly spans: readonly Span[] | null;
  readonly first: boolean;
  readonly last: boolean;
}

/** A page by what stays of it when the pages are cut again: its day, and its first words. */
interface Opens {
  readonly page: string;
  readonly cutAt: Kept["cutAt"];
}

export interface Turns {
  readonly shown: readonly PageOfDay[];
  readonly back: Opens | null;
  readonly next: Opens | null;
  /** The number of the last page shown, and of the last there is. */
  readonly upto: number;
  readonly all: number;
}

/** Where `kept` stands among its day's pages. */
function within(day: readonly PageOfDay[], cutAt: Kept["cutAt"]): number {
  if (cutAt === "end") return day.length - 1;
  if (cutAt === null) return 0;
  const past = day.findIndex((p) => {
    const s = p.spans?.[0];
    return s !== undefined && (s.block > cutAt.block || (s.block === cutAt.block && s.from > cutAt.from));
  });
  return (past < 0 ? day.length : past) - 1;
}

/** The pages on screen with `page` open, and the ones Back and Next turn the journal to. Pages pair from the first, so
 * none changes sides when another is written. */
export function spread(of: { pages: readonly PageOfDay[]; cutAt: Kept["cutAt"] }, page: BookPage, two: boolean): Turns {
  const { pages, cutAt } = of, size = two ? 2 : 1;
  const from = pages.findIndex((p) => p.page === page);
  const at = from + Math.max(0, within(pages.filter((p) => p.page === page), cutAt)), start = at - (at % size);
  const opens = (p: PageOfDay | undefined): Opens | null => p ? { page: p.page.page, cutAt: p.spans?.[0] ?? null } : null;
  const shown = pages.slice(start, start + size);
  return { shown, back: opens(pages[start - size]), next: opens(pages[start + size]), upto: start + shown.length, all: pages.length };
}

export function sheets(ctx: ScreenContext, kept: Kept, changed: () => void) {
  // a spread of its own, out of sight, whose two leaves are as tall as what is on them
  const node = el("div", "spread-probe"), trial = el("div", "book-spread");
  const bare = (): HTMLElement => el("div", "book-leaf hand");
  const empty = (): void => { trial.replaceChildren(); };   // with nothing on it, its height is the one it is never under
  node.setAttribute("aria-hidden", "true");
  node.append(trial);
  const cuts = new Map<string, { key: string; spans: Span[][] }>();
  let laid = "", fonts = 0;
  /** What a page's height goes by: the room, the leaf's width and the letters. */
  const layout = (): string => JSON.stringify([trial.offsetHeight, trial.offsetWidth, fonts,
    document.documentElement.dataset?.["journal"], getComputedStyle(document.documentElement).fontSize]);

  /** The lines of writing that the entry's part stands on, of the leaf tried. */
  const lines = (tried: HTMLElement): number => {
    const words = tried.querySelector<HTMLElement>(".book-line");
    return words ? Math.round(words.offsetHeight / parseFloat(getComputedStyle(words).lineHeight)) : 0;
  };

  const cutDay = (view: View, page: BookPage, room: number): Span[][] => {
    const key = `${laid}|${leafKey(view, page)}`, had = cuts.get(page.page);
    if (had?.key === key) return had.spans;
    const tryOut = (on: readonly Span[], first: boolean): HTMLElement => {
      const tried = leaf(ctx, view, "journal", page, first && kept.unread(view).includes(page.page), kept, { spans: on, first }, true).node;
      trial.replaceChildren(tried, bare());
      return tried;
    };
    const spans = cut(sentencesOf(view, page), (on, first) => tryOut(on, first).offsetHeight, room, (span) => lines(tryOut([span], false)));
    cuts.set(page.page, { key, spans });
    return spans;
  };

  return {
    node,
    /** Whether the pages would be cut otherwise than they last were. */
    moved: (): boolean => layout() !== laid,
    /** `others`: whose size changes the pages too. */
    watch: (...others: HTMLElement[]): void => {
      if (typeof ResizeObserver !== "undefined") {
        const watch = new ResizeObserver(changed);
        for (const n of [...others, trial]) watch.observe(n);
      }
      document.fonts?.addEventListener("loadingdone", () => { fonts++; changed(); });
    },
    /** The journal's pages in order, and which page of its day is open. */
    of: (view: View, days: readonly BookPage[], two: boolean): { pages: PageOfDay[]; cutAt: Kept["cutAt"] } => {
      laid = layout();
      const room = trial.offsetHeight;
      const pages = days.flatMap((page): PageOfDay[] => {
        if (!two || !(room > 0)) return [{ page, spans: null, first: true, last: true }];
        const spans = cutDay(view, page, room);
        return spans.map((on, n) => ({ page, spans: on, first: n === 0, last: n === spans.length - 1 }));
      });
      empty();
      return { pages, cutAt: kept.cutAt };
    },
  };
}
