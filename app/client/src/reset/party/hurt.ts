// How long a hurt keeps somebody from a card (SC27): up from bed, and then the days until they can work a full one.
import { lasting, span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import type { Wire } from "../../api/reset";

/** What the page says of somebody off their feet, wherever it says what they are doing now. Null: they are up. */
export function hurtNow(ctx: ScreenContext, view: View, person: string): string | null {
  const got = view.down.find((x) => x.person === person), now = ctx.now();
  if (!got) return null;
  if (got.bed_until === null) return ctx.word("hurt_open");
  return got.bed_until > now ? ctx.word("hurt", { t: span(got.bed_until - now) }) : null;
}

/** Nobody whose day it is is up, so nothing in it is "on now". */
export function dayHurt(ctx: ScreenContext, view: View, day: View["days"][number]): boolean {
  const one = day.person ?? (day.kind === "person" ? day.owner : null);
  const whose = day.owner === view.days[0]?.owner ? ["player"] : one !== null ? [one] : day.person_ids;
  return whose.length > 0 && whose.every((p) => hurtNow(ctx, view, p) !== null);
}

/** Null for somebody whom no hurt keeps from it, and where nobody can say for how long. */
export function hurtOf(ctx: ScreenContext, { hurts }: Pick<Wire["Party"], "hurts">, person: string): string | null {
  const h = hurts.find((x) => x.person === person), now = ctx.now();
  if (!h) return null;
  const said = [
    ...(h.bed_until > now ? [ctx.word("hurt", { t: span(h.bed_until - now) })] : []),
    ...(h.work_until > Math.max(now, h.bed_until) ? [ctx.word("full_day", { t: span(h.work_until - now) })] : [])];
  return said.length > 0 ? `${said.join(". ")}.` : null;
}

/** When somebody who is out is home, and unless it is `short` the job they are out on; or the job at home that has the player's whole day,
 *  and how long still. Null: neither, or nobody can say when. */
export function keptBy(ctx: ScreenContext, view: View, person: string, short: boolean): string | null {
  const job = view.cards.find((c) => (person === "player" ? c.card === view.away_on || c.all_day : c.out.some((p) => p.id === person)));
  const home = job?.back_at ?? job?.ready_at ?? null;
  if (!job || home === null || home <= ctx.now()) return null;
  const t = lasting(home - ctx.now());
  if (job.card !== view.away_on && job.all_day) return `${job.name}, ${ctx.word("ready_in", { t })}`;
  return short ? ctx.word("home_in", { t }) : ctx.word("away_home", { where: job.name, t });
}

/** Who can't go, each with why as it stands now, the same on a closed card as on an open one, but that a tile (`short`) names no job. */
export const keptNow = (ctx: ScreenContext, view: View, got: Pick<Wire["Party"], "hurts" | "cannot_go">, short = false): Wire["Kept"][] =>
  got.cannot_go.map((k) => ({ ...k, because: hurtOf(ctx, got, k.person) ?? keptBy(ctx, view, k.person, short) ?? k.because }));
