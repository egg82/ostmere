// How a job ended, in one line on its card: which outcome came, who was hurt and for how long (SC31). A job whose card has gone has a
// row of its own. What it said is in the strip (frame/strip.ts) and the chronicle.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";

type Ended = Wire["Ended"];

/** The jobs that ended with something to tell. One that a tap finished has had its scene, and nothing more. */
export const told = (view: View): Ended[] => view.ended.filter((e) => e.result !== null || e.lines.length + e.hurts.length > 0);

/** The last outcome, and everybody hurt. Empty: there is neither. */
export function resultOf(ctx: ScreenContext, ends: readonly Ended[]): HTMLElement[] {
  const last = ends.filter((e) => e.result !== null).at(-1);
  const hurts = new Map(ends.flatMap((e) => e.hurts.map((h) => [h.person, h] as const)));
  return [...(last ? [el("span", "ended-as", last.result!.name)] : []), ...Array.from(hurts.values(), (h) => {
    const one = el("span", "hurt-one");
    one.append(el("span", "person-name", h.name));
    if (h.bed_until > ctx.now()) one.append(" ", el("span", "hurt-until", ctx.word("hurt", { t: span(h.bed_until - ctx.now()) })));
    return one;
  })].flatMap((n) => [n, " "] as HTMLElement[]);
}

/** The jobs that ended and took their card with them. */
export function goneNodes(ctx: ScreenContext, view: View): HTMLElement[] {
  const gone = told(view).filter((e) => e.card !== null && !e.left_undone && !view.cards.some((c) => c.card === e.card && c.group !== null));
  return Array.from(new Set(gone.map((e) => e.card)), (card) => {
    const ends = gone.filter((e) => e.card === card);
    const row = el("li", "work-card marked gone-card");
    const result = el("span", "card-result");
    result.append(...resultOf(ctx, ends));
    row.append(el("h3", "gone-name card-name", ends.at(-1)!.name!), result, el("span", "new-dot"));
    return row;
  });
}
