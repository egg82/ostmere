// How long a hurt keeps somebody from a card (SC27): up from bed, and then the days until they can work a full one.
import { span } from "../shell/clock";
import type { ScreenContext } from "../shell/screen";
import type { Wire } from "../../api/reset";

/** Null for somebody whom no hurt keeps from it, and where nobody can say for how long. */
export function hurtOf(ctx: ScreenContext, { hurts }: Pick<Wire["Party"], "hurts">, person: string): string | null {
  const h = hurts.find((x) => x.person === person), now = ctx.now();
  if (!h) return null;
  const said = [
    ...(h.bed_until > now ? [ctx.word("hurt", { t: span(h.bed_until - now) })] : []),
    ...(h.work_until > Math.max(now, h.bed_until) ? [ctx.word("full_day", { t: span(h.work_until - now) })] : [])];
  return said.length > 0 ? `${said.join(". ")}.` : null;
}

/** Who can't go, each with why as it stands now, the same on a closed card as on an open one. */
export const keptNow = (ctx: ScreenContext, got: Pick<Wire["Party"], "hurts" | "cannot_go">): Wire["Kept"][] =>
  got.cannot_go.map((k) => ({ ...k, because: hurtOf(ctx, got, k.person) ?? k.because }));
