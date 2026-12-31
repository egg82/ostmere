// What the row of the player's day says, apart from how it is drawn, so that each width can draw it its own way. A tap on the
// row opens `owner`'s day. What a card's own tile shows is not said again.
import type { ScreenContext, View } from "../shell/screen";
import type { Drafts } from "./drafts";
import { idleSaid } from "../places/idle";
import { dayJob, hasHands } from "../work/facts";
import { dayLines, emptied, idleIn, idlePercent, nameOf, stalled } from "./facts";
import { refOf } from "./shares";

export interface DaySays {
  owner: string;
  /** With no mix yet: the parts of the one begun and not saved, by name. */
  parts: string[];
  /** The mix that has the hands, or gets them back: its parts, and its name unless `then` says it. Null: there is none yet. */
  mix: { name: string; parts: { share: number; faded: boolean }[] } | null;
  /** A tapped card has the hands. */
  waits: boolean;
  /** Each of these is empty while there is nothing to say. */
  then: string;
  draft: string;
  over: string;
  /** How much of the day nothing in the mix can take, or why none of it runs. */
  idle: string;
  /** Nothing in a mix the player set can run: the dot (SC72). */
  stands: boolean;
  stopped: string;
}

/** Why this mix has stopped, by both jobs (SC43). "" while it hasn't. */
export function stoppedSaid(ctx: ScreenContext, mix: View["mixes"][number] | undefined): string {
  return mix?.retired ? ctx.word("retired_heir", { card: mix.retired.name, new: mix.retired.heir.name }) : "";
}

export function daySays(ctx: ScreenContext, drafts: Drafts, view: View): DaySays | null {
  const day = view.days[0];
  if (!day) return null;
  const active = view.mixes.find((m) => m.mix === day.active);
  const running = view.mixes.find((m) => m.mix === day.running) ?? active;
  const waits = view.opened !== null && active !== undefined && day.running === null;
  const id = active?.mix ?? "", long = dayJob(view);
  const bar = day.running === null || long ? null : view.bar;   // under a whole-day job none of the mix is idle
  const begun = view.mixes.length === 0 ? drafts.of(id, []).now : [];
  const idle = idleIn(view, bar, running?.parts ?? []);
  const still = stalled(ctx, view, day, running?.parts ?? []);
  const nothing = !waits && !long && running !== undefined && emptied(view, running.parts);
  // the player has mixes, none is on, and no job and no rule has the hands (984)
  const off = view.mixes.length > 0 && running === undefined && day.job === null && !hasHands(view);
  return {
    owner: day.owner,
    parts: begun.map((p) => nameOf(view, { mix: id, name: "", parts: [], retired: null }, refOf(p))),
    mix: view.mixes.length === 0 ? null : { name: waits ? "" : running?.name ?? "", parts: running?.parts.map((p, i) => ({ share: p.share, faded: idle.empty[i]! || still[i]! })) ?? [] },
    waits,
    then: active && (long || waits || running !== active) ? ctx.word("mix_after", { mix: active.name }) : "",
    draft: drafts.has(id) ? ctx.word("draft") : "",
    over: dayLines(ctx, view.bar).words.find((w) => w.over)?.text ?? "",
    idle: day.stands_idle ? idleSaid(ctx, view, day) : idle.some || nothing ? `${ctx.word("idle")} ${idlePercent(running?.parts ?? [], idle)}%` : off ? ctx.word("idle") : "",
    stands: day.stands_idle,
    stopped: stoppedSaid(ctx, running),
  };
}
