// Why something that was asked for wasn't done, in one line, wherever it was asked.
import type { Wire } from "../../api/reset";
import { el, setText } from "../../ui/dom";
import { itemsNeeded } from "./amounts";
import type { ScreenContext, View } from "./screen";

/** No answer came to what a button asked for: the line says so, and the button asks again. */
export function noAnswer(ctx: ScreenContext, line: HTMLElement, button: HTMLElement): void {
  setText(line, ctx.word("no_answer"));
  setText(button, ctx.word("try_again"));
}

/** The written reason, or that the job meets a need nobody has. */
export const reasonOf = (ctx: ScreenContext, block: Wire["Block"]): string | null =>
  (block.unfelt ? ctx.word("rule_not", { what: block.unfelt }) : block.reason);

/** Why a tap would be refused, said before it: the written reason or each need, then each thing that is short and by how much. */
export function blockedLines(ctx: ScreenContext, block: Wire["Block"]): string[] {
  const reason = reasonOf(ctx, block);
  return [...(reason === null ? [] : [reason]), ...block.unmet, ...shortLines(ctx, block)];
}

/** What each of a day's lines that waits is short of, by its card, a node to a line (823). */
export function waitLines(ctx: ScreenContext, day: View["days"][number] | undefined): (card: string) => HTMLElement[] {
  const by = new Map((day?.line_waits ?? []).map((w) => [w.card, w.blocked]));
  return (card) => {
    const block = by.get(card);
    return block ? blockedLines(ctx, block).map((t) => el("p", "why-not", t)) : [];
  };
}

const shortLines = (ctx: ScreenContext, block: Wire["Block"]): string[] =>
  block.short.map((s) => ctx.word("short_of", { item: s.name, n: itemsNeeded(s.units) }));

/** The written reason, what is short and who can't go, each by itself; none of what is already `told`. */
export function reasons(ctx: ScreenContext, got: Pick<Wire["Refused"], "blocked" | "cannot_go">, told: readonly string[] = []): string[] {
  const fresh = (line: string): boolean => !told.includes(line);
  return [
    ...[got.blocked ? reasonOf(ctx, got.blocked) : null].flatMap((line) => (line ? [line] : [])).filter(fresh),
    ...(got.blocked?.unmet ?? []).filter(fresh),
    ...(got.blocked ? shortLines(ctx, got.blocked) : []).filter(fresh).map((line) => `${line}.`),
    ...got.cannot_go.map((k) => (k.because === null ? k.name : `${k.name}: ${k.because}`)),
  ];
}

/** A save that had moved on; else the written reason, what is short and who can't go; else that it can't be done now. Under a
 * button that says why, `told`, only what it doesn't say, and nothing if that is all. */
export function whyNot(ctx: ScreenContext, got: Wire["Refused"], told: readonly string[] = []): string {
  if (got.why === "stale") return ctx.word("moved_on");
  const said = reasons(ctx, got, told);
  return said.length > 0 || reasons(ctx, got).length > 0 ? said.join(" ") : ctx.word("cant_now");
}
