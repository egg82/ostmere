// Somebody idle because nothing in a mix the player set can run (SC72, SC43): the first job in it and why it can't.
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

/** The first job of a mix: a mix inside it is read where it stands. */
function firstJob(view: View, id: string | null, seen: readonly string[] = []): Job | undefined {
  if (id === null || seen.includes(id)) return undefined;
  for (const part of view.mixes.find((m) => m.mix === id)?.parts ?? []) {
    const job = part.kind === "card" ? part : firstJob(view, part.mix, [...seen, id]);
    if (job) return job;
  }
  return undefined;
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

/** "Rest: not tired", or "Can't do: Rest" of a job that is another's. "idle" alone where nothing can be said of the job. */
export function idleSaid(ctx: ScreenContext, view: View, day: Day | undefined): string {
  const job = firstJob(view, day?.running ?? day?.active ?? null);
  if (!job?.name) return ctx.word("idle");
  if (day?.cannot.includes(job.card)) return ctx.word("does_not", { jobs: job.name });
  const why = whyIdle(ctx, view, day, job);
  return why ? `${job.name}: ${why}` : ctx.word("idle");
}
