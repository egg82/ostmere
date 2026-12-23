// The mark on what changed: a word in a filled shape, so it shows without colour.
import { el } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import type { Change } from "./looked";

export const mark = (ctx: ScreenContext, word: "new" | "changed"): HTMLElement => el("span", "news", ctx.word(word));

/** The mark if one of `which` is among the changes. */
export const markOf = (ctx: ScreenContext, changes: ReadonlySet<Change>, ...which: Change[]): HTMLElement[] =>
  which.some((c) => changes.has(c)) ? [mark(ctx, "changed")] : [];
