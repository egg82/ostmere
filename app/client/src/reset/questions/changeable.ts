// An answer that was given, on the thing or person it is about (SC20, SC85): a closed row with the question and
// the answer that stands, which a tap opens to the whole of both. It never says what ends the chance. One that can still be
// changed looks like the question's card with its light out, with who asked and "Change", which opens the question's own page,
// where nothing is paid without the confirm.
import type { Wire } from "../../api/reset";
import { el, only, rekey, setText, tapFeedback } from "../../ui/dom";
import { fill } from "../places/townsrow";
import { face } from "../scene/face";
import type { ScreenContext, View, Where } from "../shell/screen";
import { way } from "../talk/leads";
import type { Part } from "../work/parts";
import { caseOf, costLine, whyNot } from "./says";
import { opens } from "../sound/press";

/** One that can't be changed any more: it opens to the same, with nothing to press. */
export interface Fixed {
  question: string;
  row_line: string;
  in_full: string[];
  answers: { button: string; stands: boolean }[];
  fixed: true;
  /** In the Book, while it can still be changed: where its row stands. */
  link?: { name: string; where: Where };
}

/** One that can still be changed, with the face of who asked. What the player asked alone is asked by nobody. */
export type Changing = Wire["Changeable"] & { asker: { person: string; face: string | null; name: string } | null };

export function changing(view: View, c: Wire["Changeable"]): Changing {
  const [who] = c.asks, own = c.asks.length === 1 && who?.id === "player";
  return { ...c, asker: who && !own ? { person: who.id, face: view.people.find((p) => p.person === who.id)?.face ?? null, name: who.name } : null };
}

/** Whether one of its answers stands: a question that was left has none. */
export const isDecided = (c: Pick<Changing, "answers">): boolean => c.answers.some((a) => a.stands);

/** The ones whose row stands on this thing or person, those with nothing decided first (1027). */
export function changeableOn(view: View, on: { store: string } | { card: string } | { person: string } | { place: string }): Changing[] {
  const [to, id] = Object.entries(on)[0]!;
  return view.changeable.filter((c) => c.beside.to === to && c.beside.id === id).map((c) => changing(view, c))
    .sort((a, b) => Number(isDecided(a)) - Number(isDecided(b)));
}

/** The rows on a card (SC85), under its settings. */
export function changeablePart(ctx: ScreenContext): Part {
  const node = el("div", "card-changes");
  let rows = new Map<string, Decided>();
  return {
    node,
    draw: ({ card, view }) => {
      rows = decidedRows(ctx, changeableOn(view, { card: card.card }), rows);
      only(node, Array.from(rows.values(), (r) => r.node));
      node.hidden = rows.size === 0;
    },
  };
}

/** The questions whose rows are open. A page draws its rows again from nothing, so this is kept beside them. */
const opened = new WeakMap<ScreenContext, Set<string>>();

type Row = Changing | Fixed;
export interface Decided { node: HTMLElement; draw(d: Row): void }

export function decidedRow(ctx: ScreenContext, d: Row): HTMLElement {
  const row = decided(ctx, d);
  keepFocus(row.node, d.question);
  return row.node;
}

/** Those of `given` in `parent`, each row and its buttons kept while its question is there. */
export function decidedRows(ctx: ScreenContext, given: readonly Row[], rows: Map<string, Decided>): Map<string, Decided> {
  const next = rekey([...given], (d) => d.question, rows, (d) => decided(ctx, d));
  for (const d of given) next.get(d.question)!.draw(d);
  return next;
}

function decided(ctx: ScreenContext, first: Row): Decided {
  const open = opened.get(ctx) ?? new Set<string>();
  opened.set(ctx, open);
  const question = first.question;
  const node = el("section", "changeable");
  node.dataset["question"] = question;
  const top = el("button", "decided-top");
  top.type = "button";
  const asks = el("span", "decided-question"), stands = el("span", "decided-answer");
  top.append(asks, stands);
  const rest = el("div", "decided-open");
  const change = el("button", "quiet-button decided-change");
  change.type = "button";
  opens(change);
  change.addEventListener("click", () => { tapFeedback(); ctx.asking.open(question); });
  let now = first;
  const fold = (): void => {
    const is = open.has(question), says = is ? now.in_full : [now.row_line];
    fill(asks, says, () => says.flatMap((t) => [el("span", "", t), " "]));
    top.setAttribute("aria-expanded", String(is));
    stands.hidden = is;
    rest.hidden = !is;
  };
  top.addEventListener("click", () => {
    tapFeedback();
    if (top.getAttribute("aria-expanded") === "true") open.delete(question);
    else open.add(question);
    fold();
  });
  node.append(top, rest);
  if ("link" in first && first.link) {
    const { name, where } = first.link;
    node.append(way(() => { ctx.goTo(where); }, name, (go) => { go(); }));
  }
  let asker: HTMLElement | null = null;
  const draw = (d: Row): void => {
    now = d;
    setText(stands, d.answers.find((a) => a.stands)?.button ?? "");
    const live = !("fixed" in d), who = "fixed" in d ? null : d.asker;
    node.classList.toggle("can-change", live);
    asker?.remove();
    asker = who && face(ctx.art, who.person, who.face, who.name);
    if (asker) top.prepend(asker);
    if ("fixed" in d) {
      only(rest, fixedAnswers(d));
      change.remove();
    } else {
      setText(change, ctx.word(d.answers.some((a) => a.stands) ? "change_answer" : "answer"));
      only(rest, [listOf(changes(ctx, d))]);
      if (change.parentNode !== node) node.append(change);
    }
    fold();
  };
  draw(first);
  return { node, draw };
}

/** The row this one takes the place of may have the keyboard, and is still on the page while this one is made. */
function keepFocus(node: HTMLElement, question: string): void {
  const had = document.activeElement;
  const was = had?.closest<HTMLElement>(".changeable");
  if (was?.dataset["question"] !== question) return;
  const to = had!.classList.contains("decided-top") ? ".decided-top" : ".quiet-button";
  queueMicrotask(() => node.querySelector<HTMLElement>(to)?.focus({ preventScroll: true }));
}

function line(button: string, stands: boolean): HTMLElement {
  const row = el("li");
  row.append(el("b", "", button));
  if (stands) row.setAttribute("aria-current", "true");
  return row;
}

function listOf(rows: HTMLElement[]): HTMLElement {
  const list = el("ul", "changes");
  list.append(...rows);
  return list;
}

function fixedAnswers(d: Fixed): HTMLElement[] {
  return [listOf(d.answers.map((a) => line(a.button, a.stands)))];
}

function changes(ctx: ScreenContext, c: Changing): HTMLElement[] {
  return c.answers.filter((x) => x.stands || caseOf(x) !== "hidden").map((a) => {
    const row = line(a.button, a.stands);
    if (a.stands) return row;
    const cost = costLine(ctx, a);
    if (cost) row.append(" ", el("span", "", cost));
    row.append(...whyNot(ctx, a));
    return row;
  });
}
