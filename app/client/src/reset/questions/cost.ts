// What the answers of a question cost (SC17): over them what all share, under each what sets it apart, a store now and after.
import { el } from "../../ui/dom";
import { taken } from "../head/moves";
import type { ScreenContext, View } from "../shell/screen";
import { shortBy } from "../work/facts";
import { type Answer, type Cost, NOTHING, timesOf, workOf } from "./says";

/** How many rows stand before the rest is a tap away, as many as a card's row has. */
const MOST = 4;

const sameWork = (a: Cost, b: Cost): boolean => a.work_name === b.work_name && a.cost_work === b.cost_work;
const asks = (a: Cost, p: Cost["cost"][number]): boolean => a.cost.some((x) => x.store === p.store && x.need_units === p.need_units);

/** What every one of them takes, the same of each. `stays`: the answer that takes nothing since it stands. */
export function sharedBy(answers: readonly Answer[], stays: (a: Answer) => boolean): Cost {
  const [first, ...others] = answers.map((a): Cost => (stays(a) ? NOTHING : a));
  if (!first || others.length === 0) return NOTHING;
  const work = others.every((a) => sameWork(a, first)) ? first : NOTHING;
  return { ...work, cost: first.cost.filter((p) => others.every((a) => asks(a, p))) };
}

/** The job that starts with every one of them, where it is the same job's stage for each. */
export function startedByAll(answers: readonly Answer[], stays: (a: Answer) => boolean): Answer["starts"] {
  const [first = null, ...others] = answers.map((a) => (stays(a) ? null : a.starts));
  const same = (s: Answer["starts"]): boolean => !!s && !!first && s.stages_left === first.stages_left && s.cost.length === first.cost.length
    && s.cost.every((p) => asks({ ...NOTHING, cost: first.cost }, p));
  return others.length > 0 && others.every(same) ? first : null;
}

/** What one stage of that job takes, and how many are to do. Being short of it stops nothing, so nothing is marked. */
export function startsNode(ctx: ScreenContext, view: View, s: Answer["starts"], key: string, open: Set<string>): HTMLElement | null {
  const node = s && costNode(ctx, view, { ...NOTHING, cost: s.cost }, `starts ${key}`, open, false);
  const times = s && timesOf(ctx, s, "").trim();
  if (node && times) node.append(el("span", "stages", times));
  return node;
}

export function without(a: Answer, shared: Cost): Cost {
  const work = shared.work_name === null ? a : NOTHING;
  return { work_name: work.work_name, work_one: work.work_one, cost_work: work.cost_work, cost: a.cost.filter((p) => !asks(shared, p)) };
}

/** A row for each store and one for the work, those that are short first where there are too many. `open` keeps which lists were opened,
 * `marked` shows which are short. */
export function costNode(ctx: ScreenContext, view: View, c: Cost, key: string, open: Set<string>, marked = true): HTMLElement | null {
  const rows = c.cost.map((p) => {
    const row = el("span", marked && shortBy(p) > 0 ? "price short" : "price", `${p.name} `);
    row.append(taken(ctx, view, p));
    return row;
  });
  const work = workOf(c);
  if (work !== null) rows.push(el("span", "price", work));
  if (rows.length === 0) return null;
  const node = el("div", "cost");
  if (rows.length <= MOST) { node.append(...rows); return node; }
  const short = (r: HTMLElement): boolean => r.classList.contains("short");
  const sorted = [...rows.filter(short), ...rows.filter((r) => !short(r))];
  const rest = el("button", "cost-rest");
  rest.type = "button";
  const draw = (): void => {
    const all = open.has(key);
    rest.textContent = all ? ctx.word("less") : `+${sorted.length - MOST}`;
    if (all) rest.removeAttribute("aria-label");
    else rest.setAttribute("aria-label", `${ctx.word("more")}: ${sorted.length - MOST}`);
    rest.setAttribute("aria-expanded", String(all));
    node.replaceChildren(...(all ? sorted : sorted.slice(0, MOST)), rest);
  };
  rest.addEventListener("click", () => {
    if (!open.delete(key)) open.add(key);
    draw();
    rest.focus({ preventScroll: true });
  });
  draw();
  return node;
}
