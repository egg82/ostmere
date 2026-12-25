// One page of the Book: its title, its words with every name that leads somewhere, its sketch if it has one, whose it is
// and what has gone from it (SC52, SC73).
import { el, tapFeedback } from "../../ui/dom";
import { changeableCard, changeableOn } from "../questions/changeable";
import { face } from "../scene/face";
import type { ScreenContext, View } from "../shell/screen";
import { linked, named, pageOf, whereIs } from "../talk/leads";
import type { BookPage, Kept, Part } from "./kept";

type Line = BookPage["lines"][number];

/** A person's face where the view has them. */
export function faceOf(ctx: ScreenContext, view: View, person: string, name: string): HTMLElement {
  return face(ctx.art, person, view.people.find((p) => p.person === person)?.face ?? null, name);
}

/** Changes when something drawn on the page would. */
export function leafKey(view: View, page: Pick<BookPage, "lines"> & Partial<Pick<BookPage, "person">>): string {
  const to = page.lines.flatMap((l) => l.links).map((l) => pageOf(view, l)?.id
    ?? (l.to === "question" ? [view.questions.some((q) => q.question === l.id), view.changeable.some((c) => c.question === l.id)] : null));
  const changes = page.person ? changeableOn(view, { person: page.person }) : [];
  return JSON.stringify([page, to, changes, page.lines.map((l) => l.person && whereIs(view, l.person)?.id)]);
}

export function written(ctx: ScreenContext, view: View, line: Line, cls = "book-line"): HTMLElement {
  const p = el("p", cls);
  if (line.name !== null) {
    const who = el("span", "book-who");
    who.append(line.person === null ? line.name : named(ctx, view, "person", line.person, line.name));
    p.append(who, " ");
  }
  if (!line.struck) {
    p.append(...linked(ctx, view, line.text, line.links));
    return p;
  }
  const drawn = el("s", "", line.text);
  drawn.setAttribute("aria-hidden", "true");
  p.append(drawn, el("span", "heard-only", ctx.word("struck", { text: line.text })));
  return p;
}

function sketched(ctx: ScreenContext, piece: string): HTMLElement {
  const img = el("img", "book-sketch");
  img.alt = "";
  img.addEventListener("error", () => img.remove());
  img.src = ctx.art.sketch(piece);
  return img;
}

/** Under a heading of its own. */
function under(ctx: ScreenContext, word: "decided_here" | "talked", cls: string, rows: readonly HTMLElement[]): HTMLElement {
  const node = el("section", "leaf-part"), list = el("ul", cls);
  list.append(...rows);
  node.append(el("h3", "leaf-sub", ctx.word(`heading/${word}`)), list);
  return node;
}

/** A question of theirs, and the answer that stands. */
function decided(q: BookPage["decided"][number]): HTMLElement {
  const row = el("li");
  row.dataset["question"] = q.question;
  const asked = q.asked.at(-1);
  if (asked) row.append(el("span", "decided-asked", asked));
  row.append(el("b", "", q.answer));
  return row;
}

/** A day they spoke, which opens the chronicle at it. */
function dayLink(ctx: ScreenContext, day: string, kept: Kept): HTMLElement {
  const row = el("li"), button = el("button", "quiet-button", kept.find(day)?.page.title ?? "");
  button.type = "button";
  button.dataset["page"] = day;
  button.addEventListener("click", () => { tapFeedback(); ctx.goTo({ page: "book", id: day }); });
  row.append(button);
  return row;
}

/** `title` takes the focus, so a reader starts at the top of the page. */
export function leaf(ctx: ScreenContext, view: View, part: Part, page: BookPage, fresh: boolean, kept: Kept): { node: HTMLElement; title: HTMLElement } {
  const node = el("article", part === "journal" ? "book-leaf hand" : "book-leaf");
  const head = el("header", "leaf-head");
  const title = el("h2", part === "notes" ? "leaf-title heard-only" : "leaf-title", page.title);   // the row of parts says it
  title.tabIndex = -1;
  if (page.person !== null) head.append(faceOf(ctx, view, page.person, page.title));
  head.append(title);
  if (fresh) head.append(el("span", "book-new", ctx.word("new_entry")));
  node.append(head);
  if (page.sketch !== null) node.append(sketched(ctx, page.sketch));
  node.append(...page.lines.map((l) => written(ctx, view, l)));
  if (page.person !== null) node.append(...changeableOn(view, { person: page.person }).map((c) => changeableCard(ctx, c)));
  if (page.decided.length > 0) node.append(under(ctx, "decided_here", "leaf-decided", page.decided.map((q) => decided(q))));
  if (page.days.length > 0) node.append(under(ctx, "talked", "leaf-days", page.days.map((d) => dayLink(ctx, d, kept))));
  if (page.gone.length > 0) {
    const gone = el("div", "book-gone");
    gone.append(...page.gone.map((s) => el("p", "", s)));
    node.append(gone);
  }
  return { node, title };
}
