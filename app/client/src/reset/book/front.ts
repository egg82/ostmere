// The list of the part that is up, with no page open; of the journal, only that it has no page yet. A list is built once for each form of the Book, however long it is.
import { el, tapFeedback } from "../../ui/dom";
import { waitingList } from "../questions/waiting";
import type { ScreenContext, View } from "../shell/screen";
import type { Chapter, Kept } from "./kept";
import { faceOf } from "./leaf";

const EMPTY = { journal: "journal_empty", people: "people_empty", happened: "happened_empty", done: null, notes: "notes_empty", waiting: null, long_work: null } as const;

export interface Front {
  readonly node: HTMLElement;
  draw(view: View): void;
}

function row(ctx: ScreenContext, view: View, page: Chapter["pages"][number], isNew: boolean, open: (page: string) => void): HTMLElement {
  const item = el("li");
  const node = el("button", isNew ? "book-row new" : "book-row");
  node.type = "button";
  node.addEventListener("click", () => { tapFeedback(); open(page.page); });
  node.dataset["page"] = page.page;
  if (page.person !== null) node.append(faceOf(ctx, view, page.person, page.title));
  node.append(el("span", "row-title", page.title));
  if (isNew) node.append(" ", el("span", "book-new", ctx.word("new_entry")));
  item.append(node);
  return item;
}

/** Newest first, so what was last written is at the top. */
function pageList(ctx: ScreenContext, view: View, chapter: Chapter, unread: ReadonlySet<string>, open: (page: string) => void): HTMLElement {
  const empty = EMPTY[chapter.part], hand = chapter.part === "journal" ? " hand" : "";   // as its pages (leaf.ts)
  if (chapter.pages.length === 0 && empty !== null) return el("p", `book-empty${hand}`, ctx.word(empty));
  const list = el("ol", "book-list");
  // a finished card has its name and nothing to open
  list.append(...[...chapter.pages].reverse().map((p) => (chapter.part === "done" ? el("li", "done-row", p.title) : row(ctx, view, p, unread.has(p.page), open))));
  return list;
}

export function front(ctx: ScreenContext, kept: Kept, open: (page: string) => void): Front {
  const node = el("div", "book-body");
  const waiting = waitingList(ctx);
  let listed = "";
  return {
    node,
    draw: (view) => {
      const chapter = kept.chapter();
      if (!chapter || !kept.book) return;
      const unread = kept.unread(view);
      const key = JSON.stringify([kept.book.revision, chapter.part, unread]);
      if (key !== listed) {
        listed = key;
        node.replaceChildren(chapter.part === "waiting" ? waiting.node : pageList(ctx, view, chapter, new Set(unread), open));
      }
      if (chapter.part === "waiting") waiting.draw(view);   // its rows are the view's, which move without the Book's words
    },
  };
}
