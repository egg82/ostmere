// The answers to pick from. Picking spends nothing: it marks the answer, and the bar below asks for the confirm.
import type { Wire } from "../../api/reset";
import { el, pulse } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import { caseOf, costNode, whyNot } from "./says";

type Answer = Wire["Answer"];

export interface Answers {
  readonly node: HTMLElement;
  /** Marks the one that is picked. */
  mark(answer: string | null): void;
}

export interface Picking {
  answers: Answer[];
  /** The answer that stands can't be picked: this is a change to it. */
  change: boolean;
  pick(answer: Answer): void;
}

/** Side by side when each has a text under headings (SC21), else one under another. */
export function answersOf(ctx: ScreenContext, all: Picking): Answers {
  const shown = { ...all, answers: all.answers.filter((a) => caseOf(a) !== "hidden") };
  const headed = shown.answers.length > 1 && shown.answers.every((a) => a.sections.some((s) => s.heading !== null));
  return headed ? sideBySide(ctx, shown) : listed(ctx, shown);
}

function button(a: Answer, p: Picking, told: HTMLElement[], seen: () => void = () => undefined): HTMLButtonElement {
  const node = el("button", "pick", a.button);
  const can = caseOf(a) === "open" && !(p.change && a.stands);
  node.type = "button";
  node.dataset.answer = a.answer;
  node.setAttribute("aria-pressed", String(a.stands));
  if (!can) node.setAttribute("aria-disabled", "true");
  told.forEach((t, i) => { t.id = `${a.answer}-${i}`; });
  node.setAttribute("aria-describedby", told.map((t) => t.id).join(" "));
  node.addEventListener("click", () => {
    seen();
    if (can) p.pick(a);
    else for (const t of told.filter((x) => x.className === "why-not")) pulse(t, "here");
  });
  return node;
}

/** What is under an answer's text: its cost, and why it can't be picked. */
function terms(ctx: ScreenContext, a: Answer, change: boolean): HTMLElement[] {
  if (change && a.stands) return [];
  const cost = costNode(ctx, a);
  return [...(cost ? [cost] : []), ...whyNot(ctx, a)];
}

/** With none picked, the one that stands is marked. */
function marker(buttons: HTMLButtonElement[], answers: readonly Answer[]): Answers["mark"] {
  const stands = answers.find((a) => a.stands)?.answer;
  return (answer) => { for (const b of buttons) b.setAttribute("aria-pressed", String(b.dataset.answer === (answer ?? stands))); };
}

function listed(ctx: ScreenContext, p: Picking): Answers {
  const node = el("div", "answers");
  const buttons = p.answers.map((a) => {
    const row = el("div", "answer");
    const text = a.sections.flatMap((s) => [...(s.heading === null ? [] : [el("h3", "", s.heading)]), el("p", "answer-text", s.text)]);
    const under = terms(ctx, a, p.change);
    const b = button(a, p, [...text, ...under]);
    row.append(b, ...text, ...under);
    node.append(row);
    return b;
  });
  return { node, mark: marker(buttons, p.answers) };
}

/** A row for each heading and a column for each answer. A phone shows one column, and the answers' buttons above it turn to theirs. */
function sideBySide(ctx: ScreenContext, p: Picking): Answers {
  const node = el("table", "sides");
  const cells: HTMLElement[][] = p.answers.map(() => []);
  const heads: HTMLElement[] = [];
  const turn = (to: number): void => {
    cells.forEach((column, i) => { for (const c of column) c.classList.toggle("on", i === to); });
    heads.forEach((h, i) => { h.classList.toggle("on", i === to); });
  };
  const row = (heading: string, fill: (a: Answer) => HTMLElement[]): HTMLElement => {
    const tr = el("tr");
    const th = el("th", "", heading);
    th.scope = "row";
    tr.append(th);
    p.answers.forEach((a, i) => {
      const td = el("td");
      td.append(...fill(a));
      cells[i]!.push(td);
      tr.append(td);
    });
    return tr;
  };
  const headings = [...new Set(p.answers.flatMap((a) => a.sections.map((s) => s.heading)))];
  const body = el("tbody");
  body.append(...headings.map((h) => row(h ?? "", (a) => a.sections.filter((s) => s.heading === h).map((s) => el("p", "answer-text", s.text)))));
  const under = new Map(p.answers.map((a) => [a.answer, terms(ctx, a, p.change)]));
  if ([...under.values()].some((u) => u.length > 0)) body.append(row("", (a) => under.get(a.answer)!));
  const top = el("tr");
  top.append(el("td", "corner"));
  const buttons = p.answers.map((a, i) => {
    const th = el("th");
    th.scope = "col";
    const b = button(a, p, under.get(a.answer)!, () => turn(i));
    th.append(b);
    heads.push(th);
    top.append(th);
    return b;
  });
  const head = el("thead");
  head.append(top);
  node.append(head, body);
  turn(0);
  return { node, mark: marker(buttons, p.answers) };
}
