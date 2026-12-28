// What somebody can't do of the jobs of a mix, and what they do slower or faster, said before they are moved there (SC41, SC72).
import { el } from "../../ui/dom";
import { fill } from "../places/townsrow";
import type { ScreenContext, View } from "../shell/screen";
import { WHOLE, type Part } from "./shares";

type Person = View["people"][number];

/** The jobs of a mix, those of a mix inside it among them. */
function jobsOf(view: View, parts: readonly Part[]): string[] {
  return parts.flatMap((p) => (p.kind === "card" ? [p.card] : jobsOf(view, view.mixes.find((m) => m.mix === p.mix)?.parts ?? [])));
}

/** The parts of this mix as it is saved: none where there is no such mix. */
export const savedParts = (view: View, mix: string | null | undefined): readonly Part[] => view.mixes.find((m) => m.mix === mix)?.parts ?? [];

/** A line for each job that differs, of those that `parts` work on `owner`'s day. What isn't set of a day works that place's own. */
export function bentSaid(ctx: ScreenContext, view: View, person: Person, owner: string, parts: readonly Part[]): string[] {
  const set = new Set(jobsOf(view, parts)), rest = parts.reduce((n, p) => n + p.share, 0) < WHOLE;
  return person.bent.filter((b) => set.has(b.card) || rest && b.unset.includes(owner)).flatMap((b) => {
    const job = view.cards.find((c) => c.card === b.card)?.name;
    if (job === undefined) return [];
    if (b.percent === null) return [ctx.word("does_not", { job })];
    return [ctx.word(b.percent < 0 ? "does_slower" : "does_faster", { job, n: String(Math.abs(b.percent)) })];
  });
}

/** Puts the lines in `node`, which is gone from sight with none. */
export function drawBent(node: HTMLElement, lines: readonly string[]): HTMLElement {
  fill(node, lines, () => lines.map((line) => el("span", "bent-job", line)));
  node.hidden = lines.length === 0;
  return node;
}
