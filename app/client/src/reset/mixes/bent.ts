// What somebody can't do of the jobs of a mix, and what they do slower or faster, said before they are moved there (SC41, SC72).
import { el } from "../../ui/dom";
import { fill } from "../places/townsrow";
import type { ScreenContext, View } from "../shell/screen";
import { jobsIn, partsOf } from "./inside";
import { keptOut, WHOLE, type Part } from "./shares";

type Person = View["people"][number];

/** The parts of this mix as it is saved: none where there is no such mix. */
export const savedParts = (view: View, mix: string | null | undefined): readonly Part[] => partsOf(view.mixes, mix);

const MOST = 4;

/** What keeps the mix off the row's day, by the jobs in it that are another's. "" where nothing does. */
export function keptOutSaid(ctx: ScreenContext, view: View, day: View["days"][number] | undefined, mix: string): string {
  const jobs = day ? keptOut(view, day, mix) : [];
  return jobs.length > 0 ? ctx.word("does_not", { jobs: named(jobs.map((p) => p.name ?? "\u2014")) }) : "";
}

/** The jobs' names as a line says them: the first four, then how many more. */
const named = (jobs: readonly string[]): string => [...jobs.slice(0, MOST), ...(jobs.length > MOST ? [`+${jobs.length - MOST}`] : [])].join(", ");

/** A line for each way that jobs differ, of those that `parts` work on `owner`'s day: can't, slower, faster. What isn't set of a day works
 * that place's own. */
export function bentSaid(ctx: ScreenContext, view: View, person: Person, owner: string, parts: readonly Part[]): string[] {
  const set = jobsIn(view.mixes, parts).map((p) => p.card), rest = parts.reduce((n, p) => n + p.share, 0) < WHOLE;
  /** In the mix's order, and after it what its unset part works. */
  const at = (card: string): number => (set.includes(card) ? set.indexOf(card) : set.length);
  const ways = new Map<number | null, string[]>();
  for (const b of person.bent.filter((b) => set.includes(b.card) || rest && b.unset.includes(owner)).sort((a, b) => at(a.card) - at(b.card))) {
    const job = view.cards.find((c) => c.card === b.card)?.name;
    if (job !== undefined) ways.set(b.percent, [...ways.get(b.percent) ?? [], job]);
  }
  return [...ways].sort(([a], [b]) => (a ?? -Infinity) - (b ?? -Infinity)).map(([percent, names]) => {
    const jobs = named(names);
    if (percent === null) return ctx.word("does_not", { jobs });
    return ctx.word(percent < 0 ? "does_slower" : "does_faster", { jobs, n: String(Math.abs(percent)) });
  });
}

/** Puts the lines in `node`, which is gone from sight with none. */
export function drawBent(node: HTMLElement, lines: readonly string[]): HTMLElement {
  fill(node, lines, () => lines.map((line) => el("span", "bent-line", line)));
  node.hidden = lines.length === 0;
  return node;
}
