// What the mix page calls things: the mixes in its list, its tiles, the cards it offers and what goes to waste.
import type { Wire } from "../../api/reset";
import type { ScreenContext } from "../shell/screen";
import { wastedText } from "../work/facts";
import type { Drafts } from "./drafts";
import type { Editing, Shown } from "./editing";
import { nameOf } from "./facts";
import { byRule } from "./list/list";
import { offered } from "./offered";
import type { Row } from "./rows";

export function offerRows({ view, mix, draft }: Editing): Row[] {
  return offered(view, mix, draft.now).map((ref) => ({ ref, name: nameOf(view, mix, ref), share: 0, order: null, full: null, gone: false, finished: false, empty: false, gave: 0 }));
}

export function wasteOf(ctx: ScreenContext, { waste }: Shown): string | null {
  if (!waste) return null;
  return `${ctx.word("store_full", { item: waste.name })}, ${wastedText(ctx, waste)}`;
}

/** What the tiles are. */
export function tilesLabel(ctx: ScreenContext, { view, showing, mix }: Editing, some: boolean): string {
  if (showing.kind === "mix") return mix.name;
  if (showing.kind === "add") return ctx.word("add");
  const store = view.stores.find((s) => s.store === showing.store)?.name ?? "";
  return ctx.word(some ? "makes" : "makes_none", { store });
}

/** Each mix by its name, and what sets it apart: that it can't run, isn't saved, or runs now by a rule. The new one is last. */
export function mixChoices(ctx: ScreenContext, drafts: Drafts, now: Editing): { id: string; text: string }[] {
  const { view, day } = now;
  const says = (m: Wire["Mix"]): string[] => [
    m.name, ...(m.retired ? [ctx.word("retired")] : []), ...(drafts.has(m.mix) ? [ctx.word("draft")] : []),
    ...(m.mix === day.running && day.running !== day.active ? [ctx.word("now"), ...byRule(ctx, day)] : [])];
  const added = now.unsaved && view.mixes.length > 0 && now.given || ctx.word("new_mix");
  return [...view.mixes.map((m) => ({ id: m.mix, text: says(m).join(" \u00b7 ") })), { id: "", text: added }];
}
