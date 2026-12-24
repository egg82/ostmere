// What the Book shows with no page open: its parts, how many pages are new, and the list of the part that is up. A list is
// built once for each form of the Book, however long it is.
import { el, setText, tapFeedback } from "../../ui/dom";
import { waitingList } from "../questions/waiting";
import { held } from "../shell/focus";
import type { ScreenContext, View } from "../shell/screen";
import type { Chapter, Kept, Part } from "./kept";
import { faceOf } from "./leaf";

const EMPTY = { journal: "journal_empty", people: "people_empty", happened: "happened_empty", done: null, notes: "notes_empty", waiting: null, long_work: null } as const;

export interface Front {
  readonly node: HTMLElement;
  draw(view: View): void;
}

interface Moves {
  part(part: Part): void;
  open(page: string): void;
}

function newWord(ctx: ScreenContext, n: number): string {
  return n === 1 ? ctx.word("new_page") : ctx.word("new_pages", { n: String(n) });
}

function button(cls: string, on: () => void): HTMLButtonElement {
  const node = el("button", cls);
  node.type = "button";
  node.addEventListener("click", () => { tapFeedback(); on(); });
  return node;
}

/** One part's button: its name, and how many of its pages are new. */
function partButton(ctx: ScreenContext, chapter: Chapter, unread: ReadonlySet<string>, up: boolean, moves: Moves): HTMLButtonElement {
  const node = button("book-part", () => moves.part(chapter.part));
  const n = chapter.pages.filter((p) => unread.has(p.page)).length;
  node.dataset["part"] = chapter.part;
  node.setAttribute("aria-pressed", String(up));
  node.append(el("span", "part-name", chapter.title));
  if (n > 0) node.append(" ", el("span", "book-count", String(n)), el("span", "heard-only", ` ${ctx.word("new_entry")}`));
  return node;
}

/** The new pages: how many, and the way to the first; with none, that all are read. */
function tally(ctx: ScreenContext, unread: readonly string[], moves: Moves): HTMLElement[] {
  const first = unread[0];
  if (first === undefined) return [el("p", "book-read", ctx.word("all_read"))];
  const go = button("main-button first-new", () => moves.open(first));
  go.textContent = ctx.word("first_new");
  return [el("p", "book-tally", newWord(ctx, unread.length)), go];
}

function row(ctx: ScreenContext, view: View, page: Chapter["pages"][number], isNew: boolean, moves: Moves): HTMLElement {
  const item = el("li");
  const node = button(isNew ? "book-row new" : "book-row", () => moves.open(page.page));
  node.dataset["page"] = page.page;
  if (page.person !== null) node.append(faceOf(ctx, view, page.person, page.title));
  node.append(el("span", "row-title", page.title));
  if (isNew) node.append(" ", el("span", "book-new", ctx.word("new_entry")));
  item.append(node);
  return item;
}

/** Newest first, so what was last written is at the top. */
function pageList(ctx: ScreenContext, view: View, chapter: Chapter, unread: ReadonlySet<string>, moves: Moves): HTMLElement {
  const empty = EMPTY[chapter.part], hand = chapter.part === "journal" ? " hand" : "";   // as its pages (leaf.ts)
  if (chapter.pages.length === 0 && empty !== null) return el("p", `book-empty${hand}`, ctx.word(empty));
  const list = el("ol", `book-list${hand}`);
  list.append(...[...chapter.pages].reverse().map((p) => row(ctx, view, p, unread.has(p.page), moves)));
  return list;
}

export function front(ctx: ScreenContext, kept: Kept, moves: Moves): Front {
  const node = el("div", "book-front");
  const name = el("h1", "screen-title");
  const parts = el("div", "book-parts");
  const counts = el("div", "book-counts");
  const body = el("div", "book-body");
  const waiting = waitingList(ctx);
  parts.setAttribute("role", "group");
  node.append(name, parts, counts, body);
  let listed = "";
  return {
    node,
    draw: (view) => {
      setText(name, ctx.word("heading/book"));
      const chapter = kept.chapter();
      if (!chapter || !kept.book) return;
      const unread = kept.unread(view);
      const key = JSON.stringify([kept.book.revision, chapter.part, unread]);
      if (key !== listed) {
        listed = key;
        const fresh = new Set(unread), hand = held(parts);
        parts.replaceChildren(...kept.book.chapters.map((c) => partButton(ctx, c, fresh, c === chapter, moves)));
        hand?.(parts);
        counts.replaceChildren(...tally(ctx, unread, moves));
        body.replaceChildren(chapter.part === "waiting" ? waiting.node : pageList(ctx, view, chapter, fresh, moves));
      }
      if (chapter.part === "waiting") waiting.draw(view);   // its rows are the view's, which move without the Book's words
    },
  };
}
