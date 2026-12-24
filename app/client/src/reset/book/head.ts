// The top of the Book: its title with the one row of parts beside it, and how many pages are new. It stands over whatever is up.
import { el, setText, tapFeedback } from "../../ui/dom";
import { held } from "../shell/focus";
import type { ScreenContext, View } from "../shell/screen";
import type { Chapter, Kept, Part } from "./kept";

/** One part's button: its name, and how many of its pages are new. */
function partButton(ctx: ScreenContext, chapter: Chapter, unread: ReadonlySet<string>, up: boolean, go: (part: Part) => void): HTMLButtonElement {
  const node = el("button", "book-part");
  node.type = "button";
  node.addEventListener("click", () => { tapFeedback(); go(chapter.part); });
  const n = chapter.pages.filter((p) => unread.has(p.page)).length;
  node.dataset["part"] = chapter.part;
  node.setAttribute("aria-pressed", String(up));
  node.append(el("span", "part-name", chapter.title));
  if (n > 0) node.append(" ", el("span", "book-count", String(n)), el("span", "heard-only", ` ${ctx.word("new_entry")}`));
  return node;
}

function tally(ctx: ScreenContext, n: number): string {
  if (n === 0) return ctx.word("all_read");
  return n === 1 ? ctx.word("new_page") : ctx.word("new_pages", { n: String(n) });
}

/** How much of the next part shows beside the one that is up, where the row goes on. */
const PEEK = 24;

/** The row scrolls sideways where it is too long: the part that is up is brought into it, and the page stays where it is. */
function intoRow(row: HTMLElement): void {
  const up = row.querySelector<HTMLElement>('[aria-pressed="true"]');
  if (!up) return;
  const start = up.offsetLeft - row.offsetLeft - PEEK, end = start + up.offsetWidth + 2 * PEEK;
  if (start < row.scrollLeft) row.scrollLeft = start;
  else if (end > row.scrollLeft + row.clientWidth) row.scrollLeft = end - row.clientWidth;
}

export function head(ctx: ScreenContext, kept: Kept, go: (part: Part) => void): { readonly node: HTMLElement; draw(view: View): void } {
  const node = el("div", "book-head");
  const name = el("h1", "screen-title");
  const parts = el("div", "book-parts");
  const count = el("p", "book-tally");
  parts.setAttribute("role", "group");
  node.append(name, parts, count);
  let drawn = "";
  return {
    node,
    draw: (view) => {
      setText(name, ctx.word("heading/book"));
      const up = kept.chapter();
      if (!up || !kept.book) return;
      const unread = kept.unread(view);
      const key = JSON.stringify([kept.book.revision, up.part, unread]);
      if (key === drawn) return;
      drawn = key;
      const fresh = new Set(unread), hand = held(parts), along = parts.scrollLeft;
      parts.replaceChildren(...kept.book.chapters.map((c) => partButton(ctx, c, fresh, c === up, go)));
      parts.scrollLeft = along;
      intoRow(parts);
      hand?.(parts);
      setText(count, tally(ctx, unread.length));
    },
  };
}
