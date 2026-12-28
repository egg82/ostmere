// The ways a job can end, a letter for each, and how likely each is (SC28, SC29). The figures are the server's: nothing is worked out here.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import type { Party } from "./pick";

type Chance = Wire["Chance"];
const A = 65;

/** The letters are given out in this order: the picked party's outcomes, or with nobody picked those of the first who could go. */
export function outcomesOf(party: Party): Chance[] {
  if (party.odds?.known) return party.odds.chances;
  return party.odds ? [] : party.others.find((o) => o.odds?.known)?.odds?.chances ?? [];
}

const letter = (i: number): HTMLElement => {
  const node = el("span", "letter", String.fromCharCode(A + i));
  node.setAttribute("aria-hidden", "true");
  return node;
};

/** The figure, in words where it is never or always. */
function told(ctx: ScreenContext, percent: number): string {
  return percent === 0 ? ctx.word("odds_none") : percent === 100 ? ctx.word("odds_sure") : ctx.word("odds", { p: String(percent) });
}

/** One row for each way it can end. `now` null: the figures aren't known yet, and none is shown. */
export function oddsRows(ctx: ScreenContext, all: readonly Chance[], now: readonly Chance[] | null): HTMLElement[] {
  return all.map((o, i) => {
    const row = el("li", "outcome");
    const percent = now?.find((c) => c.outcome === o.outcome)?.percent;
    const bar = el("span", "chance");
    bar.style.setProperty("--full", String((percent ?? 0) / 100));
    row.append(letter(i), el("span", "outcome-name", o.name), el("b", "outcome-n", percent === undefined ? "\u2013" : told(ctx, percent)), bar);
    return row;
  });
}

/** The odds with one more person along, by the same letters, without those that can't happen then. What only happens with them is written out. */
export function oddsWith(ctx: ScreenContext, all: readonly Chance[], now: readonly Chance[] | null, then: readonly Chance[]): HTMLElement[] {
  const heard = el("span", "heard-only", then.map((c) => `${c.name} ${told(ctx, c.percent)}`).join(", "));
  const figures = el("span", "with-them");
  figures.setAttribute("aria-hidden", "true");
  figures.append(...all.flatMap((o, i) => {
    const percent = then.find((c) => c.outcome === o.outcome)?.percent ?? 0;
    if (percent === 0) return [];
    const same = now?.find((c) => c.outcome === o.outcome)?.percent === percent;
    const one = el("span", same ? "figure same" : "figure");
    one.append(letter(i), ctx.word("odds", { p: String(percent) }));
    return [one];
  }));
  const more = then.filter((c) => !all.some((o) => o.outcome === c.outcome)).map((c) => {
    const row = el("span", "only-then", `${c.name} ${told(ctx, c.percent)}`);
    row.setAttribute("aria-hidden", "true");
    return row;
  });
  return [heard, figures, ...more];
}
