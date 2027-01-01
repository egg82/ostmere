// The answers to pick from. Picking spends nothing: it marks the answer, and the bar below asks for the confirm.
import type { Wire } from "../../api/reset";
import { el, pulse } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { costNode, sharedBy, startedByAll, startsNode, without } from "./cost";
import { caseOf, whyNot } from "./says";

type Answer = Wire["Answer"];

export interface Answers {
  readonly node: HTMLElement;
  /** Marks the one that is picked. */
  mark(answer: string | null): void;
  /** This one has been given and nothing has come back yet: no other can be picked. Null: they can again. */
  given(answer: string | null): void;
  /** The same answers with what they cost and lack as it is now, their buttons kept. False: what stands here can't show these. */
  update(answers: Answer[], view: View): boolean;
}

export interface Picking {
  answers: Answer[];
  view: View;
  /** The answer that stands can't be picked: this is a change to it. */
  change: boolean;
  pick(answer: Answer): void;
}

/** Side by side when each has a text under headings (SC21), else one under another. */
export function answersOf(ctx: ScreenContext, all: Picking): Answers {
  const shown = { ...all, answers: all.answers.filter((a) => caseOf(a) !== "hidden") };
  const headed = shown.answers.length > 1 && shown.answers.every((a) => a.sections.some((s) => s.heading !== null));
  return headed ? sideBySide(shown, new Terms(ctx, all.change, el("caption"))) : listed(shown, new Terms(ctx, all.change, el("div", "over-answers")));
}

/** Those that have a button, if they are the ones there were. */
function sameShown(was: readonly Answer[], answers: readonly Answer[]): Answer[] | null {
  const now = answers.filter((a) => caseOf(a) !== "hidden");
  return now.map((a) => a.answer).join() === was.map((a) => a.answer).join() ? now : null;
}

interface Button { node: HTMLButtonElement; set(a: Answer, told: HTMLElement[]): void; shut(on: boolean): void }

function button(first: Answer, p: Picking, seen: () => void = () => undefined): Button {
  const node = el("button", "pick", first.button);
  let a = first, can = false, told: HTMLElement[] = [];
  node.type = "button";
  node.dataset.answer = a.answer;
  node.setAttribute("aria-pressed", String(a.stands));
  const grey = (on: boolean): void => {
    if (on) node.setAttribute("aria-disabled", "true");
    else node.removeAttribute("aria-disabled");
  };
  node.addEventListener("click", () => {
    seen();
    if (can) p.pick(a);
    else for (const t of told.flatMap((x) => (x.classList.contains("why-not") ? [x] : Array.from(x.querySelectorAll<HTMLElement>(".price.short"))))) pulse(t, "here");
  });
  return {
    node,
    set: (now, says) => {
      a = now;
      told = says;
      can = caseOf(a) === "open" && !(p.change && a.stands);
      grey(!can);
      told.forEach((t, i) => { t.id ||= `${a.answer}-${i}`; });
      node.setAttribute("aria-describedby", told.map((t) => t.id).join(" "));
    },
    shut: (on) => { grey(on || !can); },
  };
}

/** What stands over all the answers, and under each one's text: what it costs of its own, and why it can't be picked. */
class Terms {
  private readonly open = new Set<string>();

  constructor(private readonly ctx: ScreenContext, private readonly change: boolean, readonly over: HTMLElement) {}

  /** What each has under it, in their order. */
  draw(answers: readonly Answer[], view: View): HTMLElement[][] {
    const stays = (a: Answer): boolean => this.change && a.stands;
    const shared = sharedBy(answers, stays), top = costNode(this.ctx, view, shared, "", this.open);
    top?.classList.add("shared");
    if (top) top.id = "answers-share";
    const all = startedByAll(answers, stays), job = startsNode(this.ctx, view, all, "", this.open);
    job?.classList.add("shared");
    if (job) job.id = "answers-start";
    this.over.replaceChildren(...[top, job].filter((n) => n !== null));
    return answers.map((a) => {
      if (stays(a)) return [];
      const own = costNode(this.ctx, view, without(a, shared), a.answer, this.open);
      const next = a.picks_job ? "picked_next" : a.hours_next ? "picked_hours" : null;
      const picks = next ? [el("p", "picked-next", this.ctx.word(next))] : [];
      const begins = all ? null : startsNode(this.ctx, view, a.starts, a.answer, this.open);
      return [...(own ? [own] : []), ...(begins ? [begins] : []), ...picks, ...whyNot(this.ctx, unsaid(a))];
    });
  }

  /** What the answer's button is described by, and points to when it can't be picked. */
  told(under: HTMLElement[]): HTMLElement[] {
    return [...Array.from(this.over.children) as HTMLElement[], ...under];
  }
}

/** Without the stores that its cost already shows as short. */
const unsaid = (a: Answer): Answer =>
  (a.blocked ? { ...a, blocked: { ...a.blocked, short: a.blocked.short.filter((s) => !a.cost.some((p) => p.store === s.store)) } } : a);

/** With none picked, the one that stands is marked. */
function marks(buttons: Button[], answers: readonly Answer[]): Pick<Answers, "mark" | "given"> {
  const stands = answers.find((a) => a.stands)?.answer;
  return {
    mark: (answer) => { for (const { node } of buttons) node.setAttribute("aria-pressed", String(node.dataset.answer === (answer ?? stands))); },
    given: (answer) => { for (const b of buttons) b.shut(answer !== null && b.node.dataset.answer !== answer); },
  };
}

function listed(p: Picking, terms: Terms): Answers {
  const node = el("div", "answers"), first = terms.draw(p.answers, p.view);
  node.append(terms.over);
  const rows = p.answers.map((a, i) => {
    const row = el("div", "answer");
    const text = a.sections.flatMap((s) => [...(s.heading === null ? [] : [el("h3", "", s.heading)]), el("p", "answer-text", s.text)]);
    const under = first[i]!;
    const b = button(a, p);
    b.set(a, [...text, ...terms.told(under)]);
    row.append(b.node, ...text, ...under);
    node.append(row);
    return { row, b, text, under };
  });
  const update = (answers: Answer[], view: View): boolean => {
    const now = sameShown(p.answers, answers), next = now && terms.draw(now, view);
    now?.forEach((a, i) => {
      const r = rows[i]!;
      for (const old of r.under) old.remove();
      r.under = next![i]!;
      r.row.append(...r.under);
      r.b.set(a, [...r.text, ...terms.told(r.under)]);
    });
    return now !== null;
  };
  return { node, ...marks(rows.map((r) => r.b), p.answers), update };
}

/** A row for each heading and a column for each answer. A phone shows one column, and the answers' buttons above it turn to theirs. */
function sideBySide(p: Picking, terms: Terms): Answers {
  const node = el("table", "sides"), first = terms.draw(p.answers, p.view);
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
  const under = new Map(p.answers.map((a, i) => [a.answer, first[i]!]));
  const priced = [...under.values()].some((u) => u.length > 0);
  if (priced) body.append(row("", (a) => under.get(a.answer)!));
  const top = el("tr");
  top.append(el("td", "corner"));
  const buttons = p.answers.map((a, i) => {
    const th = el("th");
    th.scope = "col";
    const b = button(a, p, () => turn(i));
    b.set(a, terms.told(under.get(a.answer)!));
    th.append(b.node);
    heads.push(th);
    top.append(th);
    return b;
  });
  const head = el("thead");
  head.append(top);
  node.append(terms.over, head, body);
  turn(0);
  const update = (answers: Answer[], view: View): boolean => {
    const now = sameShown(p.answers, answers), next = now && terms.draw(now, view);
    if (!now || !next || next.some((u) => u.length > 0) !== priced) return false;
    now.forEach((a, i) => {
      if (priced) cells[i]!.at(-1)!.replaceChildren(...next[i]!);
      buttons[i]!.set(a, terms.told(next[i]!));
    });
    return true;
  };
  return { node, ...marks(buttons, p.answers), update };
}
