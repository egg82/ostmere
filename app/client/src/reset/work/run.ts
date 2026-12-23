// Start on a card that is a line of the mix: the player's hands do it once, after what they are already asked to do. Null: it can't be, or is asked already.
import type { Wire } from "../../api/reset";
import type { Action } from "../shell/actions";
import type { View } from "../shell/screen";

type Entry = Extract<Action, { kind: "set_queue" }>["queue"][number];

function kept(row: View["queued"][number]): Entry {
  if (row.kind === "tap") return { kind: "tap", card: row.card, until_stages: row.until_stages };
  if (row.kind === "run") return { kind: "run", card: row.card };
  const { until } = row;
  if (until.kind === "store") return { kind: "mix", mix: row.mix, until: { kind: "store", store: until.store, level_units: until.level_units } };
  if (until.kind === "share") return { kind: "mix", mix: row.mix, until: { kind: "share", store: until.store, share: until.share } };
  return { kind: "mix", mix: row.mix, until: { kind: "skill", skill: until.skill, level: until.level } };
}

export function runOnce(view: View, card: Wire["Card"]): Action | null {
  if (card.queue_as !== "run" || card.blocked || view.queued.some((q) => q.kind === "run" && q.card === card.card)) return null;
  return { kind: "set_queue", queue: [...view.queued.map(kept), { kind: "run", card: card.card }] };
}
