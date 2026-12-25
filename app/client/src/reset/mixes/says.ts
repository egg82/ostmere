// What the row of the player's day says, apart from how it is drawn, so that each width can draw it its own way. A tap on the
// row opens `owner`'s day. What a card's own tile shows is not said again.
import type { ScreenContext, View } from "../shell/screen";
import { fullOf } from "../work/facts";
import type { Drafts } from "./drafts";
import { dayLines, idleIn, nameOf } from "./facts";
import { PERCENT, refOf } from "./shares";

export interface DaySays {
  owner: string;
  /** With no mix yet: the parts of the one begun and not saved, by name. */
  parts: string[];
  /** The mix that has the hands, or gets them back: its parts, and its name unless `then` says it. Null: there is none yet. */
  mix: { name: string; parts: { share: number; empty: boolean }[] } | null;
  /** A tapped card has the hands. */
  waits: boolean;
  /** Each of these is empty while there is nothing to say. */
  then: string;
  draft: string;
  over: string;
  /** How much of the day nothing in the mix can take. */
  idle: string;
  stopped: string;
  /** The first full store, in the mix's order, that somebody in the running mix still works for: its item. */
  full: string;
}

function wasting(view: View, parts: View["mixes"][number]["parts"], seen: readonly string[]): string | undefined {
  for (const p of parts) {
    const inside = p.kind === "card" || seen.includes(p.mix) ? [] : view.mixes.find((m) => m.mix === p.mix)?.parts ?? [];
    const found = p.kind === "card" ? fullOf(view, p.card)[0]?.name : wasting(view, inside, [...seen, p.mix]);
    if (p.share > 0 && found) return found;
  }
  return undefined;
}

export function daySays(ctx: ScreenContext, drafts: Drafts, view: View): DaySays | null {
  const day = view.days[0];
  if (!day) return null;
  const active = view.mixes.find((m) => m.mix === day.active);
  const running = view.mixes.find((m) => m.mix === day.running) ?? active;
  const waits = view.opened !== null && active !== undefined && day.running === null;
  const id = active?.mix ?? "";
  const begun = view.mixes.length === 0 ? drafts.of(id, []).now : [];
  const idle = idleIn(view, day.running === null ? null : view.bar, running?.parts ?? []);
  return {
    owner: day.owner,
    parts: begun.map((p) => nameOf(view, { mix: id, name: "", parts: [], retired: null }, refOf(p))),
    mix: view.mixes.length === 0 ? null : { name: waits ? "" : running?.name ?? "", parts: running?.parts.map((p, i) => ({ share: p.share, empty: idle.empty[i]! })) ?? [] },
    waits,
    then: active && (waits || running !== active) ? ctx.word("mix_after", { mix: active.name }) : "",
    draft: drafts.has(id) ? ctx.word("draft") : "",
    over: dayLines(ctx, view.bar).words.find((w) => w.over)?.text ?? "",
    idle: idle.some ? `${ctx.word("idle")} ${Math.round(idle.idle / PERCENT)}%` : "",
    stopped: running?.retired ? ctx.word("retired_mix", { card: running.retired.name }) : "",
    full: day.running === null ? "" : wasting(view, running?.parts ?? [], []) ?? "",
  };
}
