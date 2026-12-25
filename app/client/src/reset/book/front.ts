// The list of the part that is up, with no page open; of the journal, only that it has no page yet. A list is built once for each form of the Book, however long it is.
import { el } from "../../ui/dom";
import { waitingList } from "../questions/waiting";
import type { ScreenContext, View } from "../shell/screen";
import type { Chapter, Kept } from "./kept";

const EMPTY = { journal: "journal_empty", people: "people_empty", happened: "happened_empty", done: null, notes: "notes_empty", waiting: null, long_work: null } as const;

export interface Front {
  readonly node: HTMLElement;
  draw(view: View): void;
}

/** Newest first, so what was last written is at the top. */
function pageList(ctx: ScreenContext, chapter: Chapter): HTMLElement {
  const empty = EMPTY[chapter.part], hand = chapter.part === "journal" ? " hand" : "";   // as its pages (leaf.ts)
  if (chapter.pages.length === 0 && empty !== null) return el("p", `book-empty${hand}`, ctx.word(empty));
  const list = el("ul", "bf-cards");
  list.append(...[...chapter.pages].reverse().map((p) => el("li", "done-row", p.title)));   // the name, and nothing to open
  return list;
}

function section(heading: string, ...nodes: Node[]): HTMLElement {
  const node = el("section");
  node.append(el("h2", "leaf-sub", heading), ...nodes);
  return node;
}

/** "Done": the town's long work over the finished cards, a heading each. With no long work, the names alone. */
function donePart(ctx: ScreenContext, chapter: Chapter, work: Chapter | undefined): HTMLElement {
  if (!work) return pageList(ctx, chapter);
  const node = el("div", "bf-done");
  node.append(section(work.title, ...work.pages.flatMap((p) => p.lines.map((l) => el("p", "", l.text)))));
  if (chapter.pages.length > 0) node.append(section(ctx.word("heading/done_finished"), pageList(ctx, chapter)));
  return node;
}

export function front(ctx: ScreenContext, kept: Kept): Front {
  const node = el("div", "book-body");
  const waiting = waitingList(ctx);
  let listed = "";
  return {
    node,
    draw: (view) => {
      const chapter = kept.chapter();
      if (!chapter || !kept.book) return;
      const key = JSON.stringify([kept.book.revision, chapter.part]);
      if (key !== listed) {
        listed = key;
        node.replaceChildren(chapter.part === "waiting" ? waiting.node
          : chapter.part === "done" ? donePart(ctx, chapter, kept.book.chapters.find((c) => c.part === "long_work")) : pageList(ctx, chapter));
      }
      if (chapter.part === "waiting") waiting.draw(view);   // its rows are the view's, which move without the Book's words
    },
  };
}
