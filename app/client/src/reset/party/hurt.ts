// How long a hurt keeps somebody from a card (SC27): up from bed, and then the days until they can work a full one.
import { span } from "../shell/clock";
import type { ScreenContext } from "../shell/screen";
import type { Party } from "./pick";

/** Null for somebody whom no hurt keeps from it, and where nobody can say for how long. */
export function hurtOf(ctx: ScreenContext, party: Party, person: string): string | null {
  const h = party.hurts.find((x) => x.person === person), now = ctx.now();
  if (!h) return null;
  const said = [
    ...(h.bed_until > now ? [ctx.word("hurt", { t: span(h.bed_until - now) })] : []),
    ...(h.work_until > Math.max(now, h.bed_until) ? [ctx.word("full_day", { t: span(h.work_until - now) })] : [])];
  return said.length > 0 ? `${said.join(". ")}.` : null;
}
