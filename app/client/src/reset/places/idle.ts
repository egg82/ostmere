// Somebody idle because nothing in a mix the player set can run (SC72, SC43): the first job in it that gives a reason, with the reason.
import { reasonOf } from "../shell/refusal";
import type { ScreenContext, View } from "../shell/screen";

type Day = View["days"][number];
export type Person = View["people"][number];
type Job = Extract<View["mixes"][number]["parts"][number], { kind: "card" }>;

/** Their own day, or their crew's: while a crew has them, and where they have none of their own. On a town mix, its day while no mix of
 *  their own runs. */
export function idleDay(view: View, person: Person): Day | undefined {
  const own = view.days.find((d) => (d.person ?? d.owner) === person.person);
  const towns = !own?.running && person.in_group?.kind === "town_mix" ? person.in_group.owner : null;
  const crew = towns ?? (own ? own.crew_has : person.in_crew?.id);
  return view.days.find((d) => d.owner === crew) ?? own;
}

/** The jobs of a mix in its order: a mix inside it is read where it stands. */
function jobsOf(view: View, id: string | null, seen: readonly string[] = []): Job[] {
  if (id === null || seen.includes(id)) return [];
  return (view.mixes.find((m) => m.mix === id)?.parts ?? []).flatMap((part) => (part.kind === "card" ? [part] : jobsOf(view, part.mix, [...seen, id])));
}

/** The first thing that keeps the job from running, in few words, but for one they can't do at all. */
function whyIdle(ctx: ScreenContext, view: View, day: Day | undefined, job: Job): string | undefined {
  if (job.finished) return ctx.word("mix_finished_idle");
  const block = day?.line_waits.find((w) => w.card === job.card)?.blocked, short = block?.short[0];
  const said = block && (reasonOf(ctx, block) ?? block.unmet[0]);
  if (said) return said;
  if (short) return ctx.word("rule_lacks", { item: short.name });
  return view.cards.find((c) => c.card === job.card)?.no_room ? ctx.word("full") : undefined;
}

/** "Rest: not tired", or "Can't do: Rest" of a job that is another's, of the first job that has a reason. "idle" alone where none has. */
export function idleSaid(ctx: ScreenContext, view: View, day: Day | undefined): string {
  for (const job of jobsOf(view, day?.running ?? day?.active ?? null).filter((j) => j.name)) {
    if (day?.cannot.includes(job.card)) return ctx.word("does_not", { jobs: job.name! });
    const why = whyIdle(ctx, view, day, job);
    if (why) return `${job.name}: ${why}`;
  }
  return ctx.word("idle");
}
