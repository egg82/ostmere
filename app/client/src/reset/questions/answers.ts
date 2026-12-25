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
  /** The same answers with what they cost and lack as it is now, their buttons kept. False: what stands here can't show these. */
  update(answers: Answer[]): boolean;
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

/** Those that have a button, if they are the ones there were. */
function sameShown(was: readonly Answer[], answers: readonly Answer[]): Answer[] | null {
  const now = answers.filter((a) => caseOf(a) !== "hidden");
  return now.map((a) => a.answer).join() === was.map((a) => a.answer).join() ? now : null;
}

function button(first: Answer, p: Picking, seen: () => void = () => undefined): { node: HTMLButtonElement; set(a: Answer, told: HTMLElement[]): void } {
  const node = el("button", "pick", first.button);
  let a = first, can = false, told: HTMLElement[] = [];
  node.type = "button";
  node.dataset.answer = a.answer;
  node.setAttribute("aria-pressed", String(a.stands));
  node.addEventListener("click", () => {
    seen();
    if (can) p.pick(a);
    else for (const t of told.filter((x) => x.className === "why-not")) pulse(t, "here");
  });
  return {
    node,
    set: (now, says) => {
      a = now;
      told = says;
      can = caseOf(a) === "open" && !(p.change && a.stands);
      if (can) node.removeAttribute("aria-disabled");
      else node.setAttribute("aria-disabled", "true");
      told.forEach((t, i) => { t.id = `${a.answer}-${i}`; });
      node.setAttribute("aria-describedby", told.map((t) => t.id).join(" "));
    },
  };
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
  const rows = p.answers.map((a) => {
    const row = el("div", "answer");
    const text = a.sections.flatMap((s) => [...(s.heading === null ? [] : [el("h3", "", s.heading)]), el("p", "answer-text", s.text)]);
    const under = terms(ctx, a, p.change);
    const b = button(a, p);
    b.set(a, [...text, ...under]);
    row.append(b.node, ...text, ...under);
    node.append(row);
    return { row, b, text, under };
  });
  const update = (answers: Answer[]): boolean => {
    const now = sameShown(p.answers, answers);
    now?.forEach((a, i) => {
      const r = rows[i]!;
      for (const old of r.under) old.remove();
      r.under = terms(ctx, a, p.change);
      r.row.append(...r.under);
      r.b.set(a, [...r.text, ...r.under]);
    });
    return now !== null;
  };
  return { node, mark: marker(rows.map((r) => r.b.node), p.answers), update };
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
  const priced = [...under.values()].some((u) => u.length > 0);
  if (priced) body.append(row("", (a) => under.get(a.answer)!));
  const top = el("tr");
  top.append(el("td", "corner"));
  const buttons = p.answers.map((a, i) => {
    const th = el("th");
    th.scope = "col";
    const b = button(a, p, () => turn(i));
    b.set(a, under.get(a.answer)!);
    th.append(b.node);
    heads.push(th);
    top.append(th);
    return b;
  });
  const head = el("thead");
  head.append(top);
  node.append(head, body);
  turn(0);
  const update = (answers: Answer[]): boolean => {
    const now = sameShown(p.answers, answers), next = now?.map((a) => terms(ctx, a, p.change));
    if (!now || !next || next.some((u) => u.length > 0) !== priced) return false;
    now.forEach((a, i) => {
      if (priced) cells[i]!.at(-1)!.replaceChildren(...next[i]!);
      buttons[i]!.set(a, next[i]!);
    });
    return true;
  };
  return { node, mark: marker(buttons.map((b) => b.node), p.answers), update };
}
