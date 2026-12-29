// The mark on what changed: a word in a filled shape, so it shows without colour.
import { el } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import type { Change } from "./looked";

const WORD = { first_shown: "new_entry", new_stage: "stage_new", need_met: "need_met", price: "changed" } as const satisfies Record<Change, string>;

export const mark = (ctx: ScreenContext, change: Change): HTMLElement => el("span", "news", ctx.word(WORD[change]));

/** A mark for each of `which` that is among the changes. */
export const markOf = (ctx: ScreenContext, changes: ReadonlySet<Change>, ...which: Change[]): HTMLElement[] =>
  which.filter((c) => changes.has(c)).map((c) => mark(ctx, c));
