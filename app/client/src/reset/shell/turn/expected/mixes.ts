// Mixes after the player's own change to them: which runs, and which there are. How much each does and brings waits for the server.
import type { View } from "../../screen";

/** What runs follows, except while a rule or a job has the day. */
export const runs = (view: View, owner: string, mix: string | null): View => ({ ...view, days: view.days.map((d) => (d.owner !== owner ? d
  : { ...d, active: mix, running: d.running === d.active ? mix : d.running })) });

/** One that something still has is left: what takes its place there is the server's to say. */
export function deleted(view: View, mix: string): View {
  const held = view.days.some((d) => d.active === mix || d.running === mix || d.rules.some((r) => r.kind === "mix" && r.mix === mix))
    || view.queued.some((r) => r.kind === "mix" && r.mix === mix) || view.mixes.some((m) => m.parts.some((p) => p.kind === "mix" && p.mix === mix));
  return held ? view : { ...view, mixes: view.mixes.filter((m) => m.mix !== mix), spare_mixes: view.spare_mixes.filter((m) => m !== mix) };
}
