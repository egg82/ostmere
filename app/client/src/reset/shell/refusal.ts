// Why something that was asked for wasn't done, in one line, wherever it was asked.
import type { Wire } from "../../api/reset";
import { setText } from "../../ui/dom";
import { items, itemsNeeded } from "./amounts";
import type { ScreenContext } from "./screen";

/** No answer came to what a button asked for: the line says so, and the button asks again. */
export function noAnswer(ctx: ScreenContext, line: HTMLElement, button: HTMLElement): void {
  setText(line, ctx.word("no_answer"));
  setText(button, ctx.word("try_again"));
}

/** Why a tap would be refused, said before it: the written reason or each need, then each thing that is short and by how much. */
export function blockedLines(ctx: ScreenContext, block: Wire["Block"]): string[] {
  const short = block.short.map((s) => ctx.word("short_of", { item: s.name, n: itemsNeeded(s.units) }));
  return [...(block.reason === null ? [] : [block.reason]), ...block.unmet, ...short];
}

/** The written reason, what is short and who can't go, each by itself. */
export function reasons(ctx: ScreenContext, got: Pick<Wire["Refused"], "blocked" | "cannot_go">): string[] {
  return [
    ...(got.blocked?.reason ? [got.blocked.reason] : []),
    ...(got.blocked?.unmet ?? []),
    ...(got.blocked?.short ?? []).map((s) => `${ctx.word("short_of", { item: s.name, n: items(s.units) })}.`),
    ...got.cannot_go.map((k) => (k.because === null ? k.name : `${k.name}: ${k.because}`)),
  ];
}

/** A save that had moved on; else the written reason, what is short and who can't go; else that it can't be done now. */
export function whyNot(ctx: ScreenContext, got: Wire["Refused"]): string {
  if (got.why === "stale") return ctx.word("moved_on");
  const said = reasons(ctx, got);
  return said.length > 0 ? said.join(" ") : ctx.word("cant_now");
}
