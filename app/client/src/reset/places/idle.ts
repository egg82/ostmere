// Somebody idle because nothing in a mix the player set can run (SC72, SC43): the word, with the reason that the first job in it gives.
import { rowWaits } from "../mixes/facts";
import type { ScreenContext, View } from "../shell/screen";

type Day = View["days"][number];
export type Person = View["people"][number];

/** Their own day, or their crew's: while a crew has them, and where they have none of their own. On a town mix, its day while no mix of
 *  their own runs. */
export function idleDay(view: View, person: Person): Day | undefined {
  const own = view.days.find((d) => (d.person ?? d.owner) === person.person);
  const towns = !own?.running && person.in_group?.kind === "town_mix" ? person.in_group.owner : null;
  const crew = towns ?? (own ? own.crew_has : person.in_crew?.id);
  return view.days.find((d) => d.owner === crew) ?? own;
}

/** The first job of a mix, with whether it is finished: a mix inside it is read where it stands. */
function firstJob(view: View, id: string | null, seen: readonly string[] = []): { card: string; finished: boolean } | undefined {
  if (id === null || seen.includes(id)) return undefined;
  for (const part of view.mixes.find((m) => m.mix === id)?.parts ?? []) {
    const job = part.kind === "card" ? part : firstJob(view, part.mix, [...seen, id]);
    if (job) return job;
  }
  return undefined;
}

export function idleSaid(ctx: ScreenContext, view: View, day: Day | undefined): string {
  const job = firstJob(view, day?.running ?? day?.active ?? null);
  const why = !job ? [] : job.finished ? [ctx.word("mix_finished_idle")] : rowWaits(ctx, view, day)(job.card).map((line) => line.textContent);
  return [ctx.word("idle"), ...why].join(" \u00b7 ");
}
