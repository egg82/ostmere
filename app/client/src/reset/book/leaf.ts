// One page of the Book: its title, its words with every name that leads somewhere, its sketch if it has one, whose it is
// and what has gone from it (SC52, SC73).
import type { Wire } from "../../api/reset";
import { PageMarks } from "../../marks/layer";
import { el, tapFeedback } from "../../ui/dom";
import { changeableOn, decidedRow, type Fixed } from "../questions/changeable";
import { face } from "../scene/face";
import type { ScreenContext, View } from "../shell/screen";
import { leads, linked, named, pageOf, standsAt, way, whereIs } from "../talk/leads";
import { theirDays } from "./theirdays";
import type { BookPage, Kept, Part } from "./kept";
import type { Span } from "./pages";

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

/** What they asked and was given an answer to, and what else stands on them, as the record: none says "Change" (SC52). */
function givenOn(view: View, page: Pick<BookPage, "person" | "decided">): Fixed[] {
  const theirs = page.person === null ? [] : changeableOn(view, { person: page.person });
  const rows = [
    ...page.decided.map((q) => record(q.question, q.row_line, q.paragraphs, [{ button: q.button, stands: true }])),
    ...theirs.filter((c) => !page.decided.some((q) => q.question === c.question))
      .map((c) => record(c.question, c.row_line, c.in_full, c.answers.filter((a) => a.stands))),
  ];
  return rows.map((r): Fixed => {
    const link = standsAt(view, r.question);
    return link ? { ...r, link } : r;
  });
}

function record(question: string, row_line: string, in_full: string[], answers: Fixed["answers"]): Fixed {
  return { question, row_line, in_full, answers, fixed: true };
}

export interface Leaf {
  readonly node: HTMLElement;
  /** What on it moves with the view and not with the page. */
  draw?(view: View): void;
}

/** One page of a spread: which of the day's words are on it, and whether it is the day's first, which has the title, the
 * sketch and the marks. */
export interface Sheet {
  readonly spans: readonly Span[];
  readonly first: boolean;
}

/** A line's sentences, each with the space after it. */
function sentences(text: string): string[] {
  return Array.from(new Intl.Segmenter("en", { granularity: "sentence" }).segment(text), (s) => s.segment);
}

/** Sentences `from` to `to` of a line: its speaker at their start, each way out where its words are. */
function piece(line: Line, { from, to }: Span): Line {
  const all = sentences(line.text);
  if (from === 0 && to >= all.length) return line;
  const text = all.slice(from, to).join(""), at = all.slice(0, from).join("").length;
  const links = line.links.filter((l) => {
    const found = line.text.indexOf(l.words);
    return found < 0 ? to >= all.length : found >= at && found < at + text.length;
  });
  return { ...line, text: text.trimEnd(), links, name: from === 0 ? line.name : null, person: from === 0 ? line.person : null };
}

/** How many sentences each block of a journal page has: its lines, then what stands under them, which is never cut. */
export function sentencesOf(view: View, page: BookPage): number[] {
  return [...page.lines.map((l) => sentences(l.text).length),
    ...(page.gone.length > 0 ? [1] : []), ...(givenOn(view, page).length > 0 ? [1] : [])];
}

/** The words of a page, or of the part of it that is on a sheet. */
function body(ctx: ScreenContext, view: View, page: BookPage, sheet: Sheet | null): HTMLElement[] {
  const blocks: (() => HTMLElement)[] = page.lines.map((l, n) => () => {
    const span = sheet?.spans.find((s) => s.block === n);
    return written(ctx, view, span ? piece(l, span) : l);
  });
  if (page.gone.length > 0) {
    blocks.push(() => {
      const gone = el("div", "book-gone");
      gone.append(...page.gone.map((s) => el("p", "", s)));
      return gone;
    });
  }
  const asked = givenOn(view, page);
  if (asked.length > 0) blocks.push(() => under(ctx, "asked", "leaf-decided", asked.map((d) => decidedRow(ctx, d))));
  return sheet ? sheet.spans.map((s) => blocks[s.block]!()) : blocks.map((b) => b());
}

/** Brings the sentence `from` of the day's line `block` to the top of what scrolls `node`. */
export function reveal(node: HTMLElement, page: BookPage, { block, from }: { readonly block: number; readonly from: number }): void {
  const line = node.querySelectorAll(".book-line")[block], box = node.parentElement;
  if (!line || !box) return;
  const text = page.lines[block]!.text;
  // the speaker stands before the line's own words
  let at = line.textContent!.length - text.length + sentences(text).slice(0, from).join("").length;
  const walk = document.createTreeWalker(line, NodeFilter.SHOW_TEXT);
  let words = walk.nextNode() as Text | null;
  while (words && at >= words.length) { at -= words.length; words = walk.nextNode() as Text | null; }
  if (!words) return;
  const range = document.createRange();
  range.setStart(words, at);
  range.setEnd(words, at + 1);
  box.scrollTop += range.getBoundingClientRect().top - box.getBoundingClientRect().top - 8;
}

/** A journal page's words on a paper of their own. */
function papered(node: HTMLElement): HTMLElement {
  const paper = el("div", "leaf-paper");
  paper.append(...node.childNodes);
  node.append(paper);
  return paper;
}

/** The paper's marks over it (design 84). A mark's place is seeded by the page's day, which a page that gets another line
 * keeps, unlike the end of its id. */
function marked(node: HTMLElement, paper: HTMLElement, page: BookPage): void {
  const marks = new PageMarks(paper, { words: ".leaf-title, .book-new, .book-line", blocks: ".book-sketch, .book-gone",
    fold: () => !node.parentElement?.classList.contains("book-spread") ? null : node.nextElementSibling ? "right" : "left" });
  paper.append(marks.layer);
  const day = page.page.slice(0, page.page.lastIndexOf("_"));
  marks.show(page.stains.map((kind) => ({ kind, key: `marks|${day}|${kind}` })));
}

/** The title takes the focus, so a reader starts at the top of the page. A later page of a day has it to be heard only.
 * `bare`: without marks, to be measured. */
export function leaf(ctx: ScreenContext, view: View, part: Part, page: BookPage, fresh: boolean, kept: Kept, sheet: Sheet | null = null, bare = false): Leaf {
  const node = el("article", part === "journal" ? "book-leaf hand" : "book-leaf");
  const first = sheet?.first !== false;
  const title = el("h2", part === "notes" || !first ? "leaf-title heard-only" : "leaf-title", page.title);   // the row of parts says it
  title.tabIndex = -1;
  if (first) {
    const head = el("header", "leaf-head");
    if (page.person !== null) head.append(faceOf(ctx, view, page.person, page.title));
    head.append(title);
    if (fresh) head.append(el("span", "book-new", ctx.word("new_entry")));
    node.append(head);
    if (page.sketch !== null) node.append(sketched(ctx, page.sketch));
  } else node.append(title);
  node.append(...body(ctx, view, page, sheet));
  if (part === "journal") {
    const paper = papered(node);
    if (first && !bare) marked(node, paper, page);
  }
  if (page.person === null || page.day_ids.length === 0) return { node };
  const days = theirDays(ctx, kept, { page: page.page, person: page.person, day_ids: page.day_ids });
  node.append(under(ctx, "talked", "leaf-days", [days.node]));
  return { node, draw: days.draw };
}
