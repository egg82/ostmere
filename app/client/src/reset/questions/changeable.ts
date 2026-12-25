// An answer that was given, on the page of the person or place it is about (SC20): a closed row with the question on one line and
// the answer that stands, which a tap opens to the whole of both. It never says what ends the chance. "Change" opens the question's
// own page, where nothing is paid without the confirm.
import type { Wire } from "../../api/reset";
import { el, tapFeedback } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { caseOf, costLine, whyNot } from "./says";

/** One that can't be changed any more: it opens to the same, with nothing to press. */
export interface Fixed {
  question: string;
  paragraphs: string[];
  answers: { button: string; stands: boolean }[];
  fixed: true;
}

/** The ones for one page: a person's, or a place's own. */
export function changeableOn(view: View, on: { person: string } | { place: string }): Wire["Changeable"][] {
  return view.changeable.filter((c) => ("person" in on ? c.person === on.person : c.person === null && c.place === on.place));
}

/** The questions whose rows are open. A page draws its rows again from nothing, so this is kept beside them. */
const opened = new WeakMap<ScreenContext, Set<string>>();

export function decidedRow(ctx: ScreenContext, d: Wire["Changeable"] | Fixed): HTMLElement {
  const open = opened.get(ctx) ?? new Set<string>();
  opened.set(ctx, open);
  const node = el("section", "changeable");
  node.dataset["question"] = d.question;
  const top = el("button", "decided-top");
  top.type = "button";
  const asks = el("span", "decided-question");
  for (const t of d.paragraphs) asks.append(el("span", "", t), " ");
  const stands = el("span", "decided-answer", d.answers.find((a) => a.stands)?.button ?? "");
  top.append(asks, stands);
  const rest = el("div", "decided-open");
  rest.append(...("fixed" in d ? fixedAnswers(d) : changes(ctx, d)));
  const fold = (): void => {
    const is = open.has(d.question);
    top.setAttribute("aria-expanded", String(is));
    stands.hidden = is;
    rest.hidden = !is;
  };
  top.addEventListener("click", () => {
    tapFeedback();
    if (top.getAttribute("aria-expanded") === "true") open.delete(d.question);
    else open.add(d.question);
    fold();
  });
  fold();
  node.append(top, rest);
  keepFocus(node, d.question);
  return node;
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

function changes(ctx: ScreenContext, c: Wire["Changeable"]): HTMLElement[] {
  const rows = c.answers.filter((x) => x.stands || caseOf(x) !== "hidden").map((a) => {
    const row = line(a.button, a.stands);
    if (a.stands) return row;
    const cost = costLine(a);
    if (cost) row.append(" ", el("span", "", cost));
    row.append(...whyNot(ctx, a));
    return row;
  });
  const change = el("button", "quiet-button", ctx.word("change_answer"));
  change.type = "button";
  change.addEventListener("click", () => { tapFeedback(); ctx.asking.open(c.question); });
  return [listOf(rows), change];
}
