// One page of the Book: its title, its words with every name that leads somewhere, its sketch if it has one, whose it is
// and what has gone from it (SC52, SC73).
import type { Wire } from "../../api/reset";
import { PageMarks } from "../../marks/layer";
import { el, tapFeedback } from "../../ui/dom";
import { changeableOn, decidedRow } from "../questions/changeable";
import { face } from "../scene/face";
import type { ScreenContext, View } from "../shell/screen";
import { leads, linked, named, pageOf, way, whereIs } from "../talk/leads";
import { theirDays } from "./theirdays";
import type { BookPage, Kept, Part } from "./kept";

type Line = Wire["Line"];

/** A person's face where the view has them. */
export function faceOf(ctx: ScreenContext, view: View, person: string, name: string): HTMLElement {
  return face(ctx.art, person, view.people.find((p) => p.person === person)?.face ?? null, name);
}

/** Changes when something drawn on the page would. */
export function leafKey(view: View, page: { lines: readonly Line[] } & Partial<Pick<BookPage, "person" | "decided">>): string {
  const to = page.lines.flatMap((l) => [...l.links, ...(l.leads ? [l.leads] : [])]).map((l) => pageOf(view, l)?.id
    ?? (l.to === "question" ? [view.questions.some((q) => q.question === l.id), view.changeable.some((c) => c.question === l.id)] : null));
  const changes = page.person ? givenOn(view, { person: page.person, decided: page.decided ?? [] }) : [];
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
    const go = line.leads && leads(ctx, view, line.leads);   // where a tap on the note goes (SC2)
    p.append(...(go ? [way(go, line.text, (g) => { g(); })] : linked(ctx, view, line.text, line.links)));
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
function under(ctx: ScreenContext, word: "asked" | "talked", cls: string, rows: readonly HTMLElement[]): HTMLElement {
  const node = el("section", "leaf-part"), list = el("div", cls);
  list.append(...rows);
  node.append(el("h3", "leaf-sub", ctx.word(`heading/${word}`)), list);
  return node;
}

type Given = Parameters<typeof decidedRow>[1];

/** What they asked and was given an answer to. One that can be changed is as the view has it, with what each change costs. */
function givenOn(view: View, page: Pick<BookPage, "person" | "decided">): Given[] {
  const theirs = page.person === null ? [] : changeableOn(view, { person: page.person });
  const rows = page.decided.map((q): Given => (q.change ? view.changeable.find((c) => c.question === q.question) : undefined)
    ?? { question: q.question, row_line: q.row_line, in_full: q.paragraphs, answers: [{ button: q.button, stands: true }], fixed: true });
  return [...rows, ...theirs.filter((c) => !page.decided.some((q) => q.question === c.question))];
}

export interface Leaf {
  readonly node: HTMLElement;
  /** What on it moves with the view and not with the page. */
  draw?(view: View): void;
}

/** A journal page's words on a paper of their own, with its marks over it (design 84). A mark's place is seeded by the
 * page's day, which a page that gets another line keeps, unlike the end of its id. */
function marked(node: HTMLElement, page: BookPage): void {
  const paper = el("div", "leaf-paper");
  paper.append(...node.childNodes);
  const marks = new PageMarks(paper, { words: ".leaf-title, .book-new, .book-line", blocks: ".book-sketch, .book-gone",
    fold: () => !node.parentElement?.classList.contains("book-spread") ? null : node.nextElementSibling ? "right" : "left" });
  paper.append(marks.layer);
  node.append(paper);
  const day = page.page.slice(0, page.page.lastIndexOf("_"));
  marks.show(page.stains.map((kind) => ({ kind, key: `marks|${day}|${kind}` })));
}

/** The title takes the focus, so a reader starts at the top of the page. */
export function leaf(ctx: ScreenContext, view: View, part: Part, page: BookPage, fresh: boolean, kept: Kept): Leaf {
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
  if (page.gone.length > 0) {
    const gone = el("div", "book-gone");
    gone.append(...page.gone.map((s) => el("p", "", s)));
    node.append(gone);
  }
  const asked = givenOn(view, page);
  if (asked.length > 0) node.append(under(ctx, "asked", "leaf-decided", asked.map((d) => decidedRow(ctx, d))));
  if (part === "journal") marked(node, page);
  if (page.person === null || page.day_ids.length === 0) return { node };
  const days = theirDays(ctx, kept, { page: page.page, person: page.person, day_ids: page.day_ids });
  node.append(under(ctx, "talked", "leaf-days", [days.node]));
  return { node, draw: days.draw };
}
