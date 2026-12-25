// What is open in the Book's page: one page, or the journal as a spread of two where the column has the width, which the
// bar's arrows turn. A page is read by being drawn here.
import { el } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import type { BarShows } from "./bar";
import type { BookPage, Chapter, Kept } from "./kept";
import { leaf, leafKey, type Leaf } from "./leaf";

export interface Over {
  readonly node: HTMLElement;
  /** False: no page is open, or the one that was is gone from the Book. */
  draw(view: View): boolean;
  /** What the bar has for the page that is up. */
  way(): BarShows;
  /** Turns the journal. False: it isn't up, or there is no page that way. */
  turn(by: -1 | 1): boolean;
}

/** The pages on screen with `page` open, and the ones Back and Next turn the journal to. Its pages pair from the first, so
 * none changes sides when another is written. */
function spread(pages: readonly BookPage[], page: BookPage, two: boolean): { shown: BookPage[]; back: string | null; next: string | null } {
  const size = two ? 2 : 1, at = pages.indexOf(page), start = at - (at % size);
  return { shown: pages.slice(start, start + size), back: pages[start - size]?.page ?? null, next: pages[start + size]?.page ?? null };
}

export function over(ctx: ScreenContext, kept: Kept, back: () => void, turned: (by: -1 | 1) => void, resized: () => void, led: () => boolean): Over {
  const node = el("div", "book-open");
  const holder = el("div");
  /** The journal's Back and Next, while it is what is up. */
  let turns: { back: string | null; next: string | null } | null = null;
  let way: BarShows = null;
  // as wide as the narrowest column that holds two pages
  const measure = el("div", "spread-measure"), ruler = el("div");
  measure.append(ruler);
  node.append(measure, holder);
  const two = (): boolean => node.clientWidth > 0 && node.clientWidth >= ruler.clientWidth;
  let drawn = "", paired = false, up: Leaf[] = [];
  swipes(node, (by) => { if (turns) turned(by); });
  /** Whether each page on screen was new as it was opened, which it goes on saying while it is up. */
  const fresh = new Map<string, boolean>();
  if (typeof ResizeObserver !== "undefined") {
    const watch = new ResizeObserver(() => { if (turns && node.clientWidth > 0 && two() !== paired) resized(); });
    watch.observe(node);
    watch.observe(ruler);
  }
  return {
    node,
    way: () => way,
    turn: (by) => {
      const to = by < 0 ? turns?.back : turns?.next;
      if (!to) return false;
      kept.page = to;
      return true;
    },
    draw: (view) => {
      const found = kept.page === null ? null : kept.find(kept.page);
      if (!found) {
        kept.page = null;
        turns = null;
        way = null;
        drawn = "";
        fresh.clear();
        return false;
      }
      const { chapter, page } = found, journal = chapter.part === "journal";
      node.hidden = false;   // its width is what says how many pages there are
      paired = journal && two();
      const at = journal ? spread(chapter.pages, page, paired) : null, shown = at?.shown ?? [page];
      turns = at;
      for (const id of fresh.keys()) if (!shown.some((p) => p.page === id)) fresh.delete(id);
      for (const p of shown) {
        if (!fresh.has(p.page)) fresh.set(p.page, kept.unread(view).includes(p.page));
        kept.read(view, p.page);
      }
      const key = JSON.stringify([paired, shown.map((p) => leafKey(view, p))]);
      if (key !== drawn) {
        drawn = key;
        up = shown.map((p) => leaf(ctx, view, chapter.part, p, fresh.get(p.page)!, kept));
        holder.replaceChildren(shown.length === 1 && !paired ? up[0]!.node : open(up.map((l) => l.node)));
      }
      for (const l of up) l.draw?.(view);
      if (at) {
        const last = chapter.pages.indexOf(shown.at(-1)!) + 1;
        way = { kind: "turns", at: ctx.word("bar_need", { n: String(last), all: String(chapter.pages.length) }), back: at.back === null ? null : () => turned(-1), on: at.next === null ? null : () => turned(1) };
      } else {
        // the notes have no list they were opened from, and a page a link led to has the Back under the home screen's page
        way = { kind: "page", to: chapter.title, back: chapter.part === "notes" || led() ? null : back };
      }
      return true;
    },
  };

  /** Two leaves side by side: after the newest page, the second is bare. */
  function open(leaves: readonly HTMLElement[]): HTMLElement {
    const pair = el("div", "book-spread");
    pair.append(...leaves);
    if (leaves.length === 1) {
      const bare = el("div", "book-leaf hand");
      bare.setAttribute("aria-hidden", "true");
      pair.append(bare);
    }
    return pair;
  }
}

/** A finger drawn across: rightward is back, as a leaf is turned. */
function swipes(node: HTMLElement, turn: (by: -1 | 1) => void): void {
  let from: { x: number; y: number } | null = null;
  node.addEventListener("touchstart", (e) => {
    const t = e.touches.length === 1 ? e.touches[0]! : null;
    from = t && { x: t.clientX, y: t.clientY };
  }, { passive: true });
  node.addEventListener("touchend", (e) => {
    const t = e.changedTouches[0];
    if (!from || !t) return;
    const dx = t.clientX - from.x, dy = t.clientY - from.y;
    from = null;
    if (Math.abs(dx) > 60 && Math.abs(dx) > 2 * Math.abs(dy)) turn(dx > 0 ? -1 : 1);
  }, { passive: true });
}
