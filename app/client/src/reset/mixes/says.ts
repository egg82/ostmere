// What the row of the player's day says, apart from how it is drawn, so that each width can draw it its own way. A tap on the
// row opens `owner`'s day. What a card's own tile shows is not said again.
import type { ScreenContext, View } from "../shell/screen";
import type { Drafts } from "./drafts";
import { dayLines, nameOf } from "./facts";
import { refOf } from "./shares";

export interface DaySays {
  owner: string;
  /** With no mix yet: the parts of the one begun and not saved, by name. */
  parts: string[];
  /** The mix that has the hands, or gets them back: its shares, and its name unless `then` says it. Null: there is none yet. */
  mix: { name: string; shares: number[] } | null;
  /** A tapped card has the hands. */
  waits: boolean;
  /** Each of these is empty while there is nothing to say. */
  then: string;
  draft: string;
  over: string;
  stopped: string;
}

export function daySays(ctx: ScreenContext, drafts: Drafts, view: View): DaySays | null {
  const day = view.days[0];
  if (!day) return null;
  const active = view.mixes.find((m) => m.mix === day.active);
  const running = view.mixes.find((m) => m.mix === day.running) ?? active;
  const waits = view.opened !== null && active !== undefined && day.running === null;
  const id = active?.mix ?? "";
  const begun = view.mixes.length === 0 ? drafts.of(id, []).now : [];
  return {
    owner: day.owner,
    parts: begun.map((p) => nameOf(view, { mix: id, name: "", parts: [], retired: null }, refOf(p))),
    mix: view.mixes.length === 0 ? null : { name: waits ? "" : running?.name ?? "", shares: running?.parts.map((p) => p.share) ?? [] },
    waits,
    then: active && (waits || running !== active) ? ctx.word("mix_after", { mix: active.name }) : "",
    draft: drafts.has(id) ? ctx.word("draft") : "",
    over: dayLines(ctx, view.bar).words.find((w) => w.over)?.text ?? "",
    stopped: running?.retired ? ctx.word("retired_mix", { card: running.retired.name }) : "",
  };
}
