// What is open under the row of parts, with Back and Next under it: one page, or the journal as a spread of two where the
// column has the width, which Back and Next turn. A page is read by being drawn here.
import { el, setText, tapFeedback } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import type { BookPage, Chapter, Kept } from "./kept";
import { leaf, leafKey } from "./leaf";

export interface Over {
  readonly node: HTMLElement;
  /** False: no page is open, or the one that was is gone from the Book. */
  draw(view: View): boolean;
  /** Turns the journal. False: it isn't up, or there is no page that way. */
  turn(by: -1 | 1): boolean;
}

function button(cls: string, on: () => void): HTMLButtonElement {
  const node = el("button", cls);
  node.type = "button";
  node.addEventListener("click", () => { tapFeedback(); on(); });
  return node;
}

/** The pages on screen with `page` open, and the ones Back and Next turn the journal to. Its pages pair from the first, so
 * none changes sides when another is written. */
function spread(pages: readonly BookPage[], page: BookPage, two: boolean): { shown: BookPage[]; back: string | null; next: string | null } {
  const size = two ? 2 : 1, at = pages.indexOf(page), start = at - (at % size);
  return { shown: pages.slice(start, start + size), back: pages[start - size]?.page ?? null, next: pages[start + size]?.page ?? null };
}

export function over(ctx: ScreenContext, kept: Kept, back: () => void, onward: () => void, turned: (by: -1 | 1) => void, resized: () => void, led: () => boolean): Over {
  const node = el("div", "book-open");
  const holder = el("div");
  const bar = el("div", "book-bar");
  /** The journal's Back and Next, while it is what is up. */
  let turns: { back: string | null; next: string | null } | null = null;
  const out = button("quiet-button", () => { if (turns) turned(-1); else back(); });
  const next = button("main-button", () => { if (turns) turned(1); else onward(); });
  bar.append(out, next);
  // as wide as the narrowest column that holds two pages
  const measure = el("div", "spread-measure"), ruler = el("div");
  measure.append(ruler);
  node.append(measure, holder, bar);
  const two = (): boolean => node.clientWidth > 0 && node.clientWidth >= ruler.clientWidth;
  let drawn = "", paired = false;
  /** Whether each page on screen was new as it was opened, which it goes on saying while it is up. */
  const fresh = new Map<string, boolean>();
  if (typeof ResizeObserver !== "undefined") {
    const watch = new ResizeObserver(() => { if (turns && node.clientWidth > 0 && two() !== paired) resized(); });
    watch.observe(node);
    watch.observe(ruler);
  }
  return {
    node,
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
        holder.replaceChildren(shown.length === 1 && !paired ? one(view, chapter, shown[0]!) : open(view, chapter, shown));
      }
      setText(out, ctx.word("back"));
      setText(next, ctx.word("next"));
      // the notes have no list they were opened from, and a page a link led to has the Back under the home screen's page
      out.hidden = at ? at.back === null : chapter.part === "notes" || led();
      next.hidden = at ? at.next === null : kept.next(view, page.page) === null;
      bar.hidden = out.hidden && next.hidden;
      return true;
    },
  };

  function one(view: View, chapter: Chapter, page: BookPage): HTMLElement {
    return leaf(ctx, view, chapter.part, page, fresh.get(page.page)!, kept).node;
  }

  /** Two leaves side by side: after the newest page, the second is bare. */
  function open(view: View, chapter: Chapter, shown: readonly BookPage[]): HTMLElement {
    const pair = el("div", "book-spread");
    pair.append(...shown.map((p) => one(view, chapter, p)));
    if (shown.length === 1) {
      const bare = el("div", "book-leaf hand");
      bare.setAttribute("aria-hidden", "true");
      pair.append(bare);
    }
    return pair;
  }
}
