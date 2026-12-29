// When a job under the player's own hands has ended while the page was in sight (SC87), told from one view to the next. The
// rounds of a mix, in Next or not, and a rule's job are not theirs in this.
import type { Wire } from "../../api/reset";

type View = Wire["View"];

/** The queue's row that the hands are on. */
const inNext = (view: View) => (view.queued_on === null ? undefined : view.queued[view.queued_on]);

function inHand(view: View): string | null {
  const day = view.days[0], row = inNext(view);
  if (!day?.job || row?.kind === "mix") return null;
  return day.rule_on === null || (row && "card" in row && row.card === day.job) ? day.job : null;
}

/** `card` had the hands in `was`, and something of it has ended by `now`. */
function ended(was: View, now: View, card: string): boolean {
  const row = inNext(now);
  if (row?.kind === "run" && row.card === card) return false;
  const before = was.cards.find((c) => c.card === card), after = now.cards.find((c) => c.card === card);
  if (!before) return false;
  if (!after) return true;
  const done = (c: typeof before) => c.stages.filter((s) => s.done).length;
  return (after.times ?? 0) > (before.times ?? 0) || done(after) > done(before)
    || now.ended.some((e) => e.card === card && !was.ended.some((o) => o.card === card && o.at === e.at));
}

export function jobEnds() {
  let was: View | null = null;
  return {
    /** The page is hidden: what ends before it is seen again is never sounded. */
    away(): void { was = null; },
    /** True where a job has ended since the last view. */
    seen(view: View): boolean {
      const card = was && inHand(was), done = card ? ended(was!, view, card) : false;
      was = view;
      return done;
    },
  };
}
