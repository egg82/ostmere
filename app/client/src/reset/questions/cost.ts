// What the answers of a question cost (SC17): over them what all share, under each what sets it apart, a store now and after.
import { el } from "../../ui/dom";
import { taken } from "../head/moves";
import type { ScreenContext, View } from "../shell/screen";
import { shortBy } from "../work/facts";
import { type Answer, type Cost, NOTHING, workOf } from "./says";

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

export function without(a: Answer, shared: Cost): Cost {
  const work = shared.work_name === null ? a : NOTHING;
  return { work_name: work.work_name, work_one: work.work_one, cost_work: work.cost_work, cost: a.cost.filter((p) => !asks(shared, p)) };
}

/** A row for each store and one for the work, those that are short first where there are too many. `open` keeps which lists were opened. */
export function costNode(ctx: ScreenContext, view: View, c: Cost, key: string, open: Set<string>): HTMLElement | null {
  const rows = c.cost.map((p) => {
    const row = el("span", shortBy(p) > 0 ? "price short" : "price", `${p.name} `);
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
