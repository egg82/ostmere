// What an edit does past the rows: the goal's line under the bar while its time moves, the falling stores that no row makes, and the
// other changed stores behind one button.
import type { Wire } from "../../../api/reset";
import { el, setText } from "../../../ui/dom";
import { days, hoursOf, span } from "../../shell/clock";
import type { ScreenContext } from "../../shell/screen";
import { realStores } from "../../shell/parts";
import { change, makes, side, soon, storeLine, takes, times, type Line, type Sides } from "./does";

type Preview = Wire["Preview"];

const HOUR = 3600, DAY = 24 * HOUR;

/** How far a preview that was cut short looked: whole days, or whole hours under one. Null: not an hour. */
function beyond(ctx: ScreenContext, p: Preview): string | null {
  const reached = p.until_at - ctx.now();
  if (reached < HOUR) return null;
  return ctx.word("goal_beyond", { d: reached < DAY ? hoursOf(Math.floor(reached / HOUR)) : days(Math.floor(reached / DAY)) });
}

/** When a goal lands on one side, in seconds from now. "never" is said only of a preview that looked all the way. */
const landsIn = (ctx: ScreenContext, d: number | null, p: Preview): string | null => {
  if (d !== null) return ctx.word("goal_in", { d: span(d) });
  return p.whole ? ctx.word("goal_never") : beyond(ctx, p);
};

interface Moved { name: string; said: (Node | string)[]; limit: Wire["Thing"] | null }

/** The first goal whose time reads differently as edited than as saved. With none, one that an edit leaves past what either preview looked
 * at: how far they looked differs by itself, so it says only the edit's reach, and no move. */
function movedGoal(ctx: ScreenContext, saved: Preview, after: Preview, pending: boolean): Moved | null {
  const now = ctx.now();
  let past: Moved | null = null;
  for (const l of after.landings) {
    const was = saved.landings.find((w) => w.card === l.card);
    if (!was) continue;
    const from = was.lands_at === null ? null : was.lands_at - now, to = l.lands_at === null ? null : l.lands_at - now;
    if (from !== null && from <= 0) continue;
    const before = landsIn(ctx, from, saved), then = landsIn(ctx, to, after);
    if (before === null || then === null) continue;
    if (from === null && to === null && !(saved.whole && after.whole)) {
      if (saved !== after) past ??= { name: l.name, said: [then], limit: l.short_of ?? was.short_of };
      continue;
    }
    if (before === then) continue;
    if (pending) return { name: l.name, said: soon(ctx, from), limit: l.short_of ?? was.short_of };
    const said = from !== null && to !== null ? times(ctx, "goal_in", from, to) : [change(ctx, before, then)];
    return { name: l.name, said, limit: l.short_of ?? was.short_of };
  }
  return past && pending ? { ...past, said: soon(ctx, null) } : past;
}

/** `makers` gets the store that limits the goal, whose button is pressed (SC40). */
export function goalLine(ctx: ScreenContext, makers: (store: string) => void): { node: HTMLElement; draw(sides: Sides, saved: Preview | null, shown: string | null): void } {
  const node = el("p", "mt-goal");
  node.setAttribute("aria-live", "polite");
  const name = el("span"), short = el("button", "quiet-button mt-short"), time = el("span");
  short.type = "button";
  short.addEventListener("click", () => { makers(short.dataset["store"]!); });
  node.append(name, " ", short, " ", time);
  return {
    node,
    draw: ({ view, after, pending = false }, saved, shown) => {
      const moved = saved && after ? movedGoal(ctx, saved, after, pending) : null;
      node.hidden = !moved;
      if (!moved) return;
      setText(name, moved.name);
      const limit = view.stores.some((s) => s.store === moved.limit?.id) ? moved.limit : null;
      short.hidden = !limit;
      if (limit) {
        short.dataset["store"] = limit.id;
        short.setAttribute("aria-expanded", String(shown === limit.id));
        setText(short, limit.name);
      }
      time.replaceChildren(...moved.said);
    },
  };
}

/** `cards` are the mix's, `open` the one whose row is open: what a row says isn't said again. */
export function restLines(ctx: ScreenContext, sides: Sides, cards: readonly string[], open: string | null): { falling: Line[]; other: Line[] } {
  const made = new Set(cards.flatMap((c) => makes(sides.view, c)).map((s) => s.store));
  const taken = new Set(open === null ? [] : takes(ctx, sides, open).map((s) => s.store));
  const left = realStores(sides.view).filter((s) => s.now && !made.has(s.store) && !taken.has(s.store));
  const falls = left.filter((s) => side(ctx, s, sides.after ?? sides.was).rate < 0);
  const other = left.filter((s) => !falls.includes(s) && sides.was !== null && side(ctx, s, sides.after ?? sides.was).rate !== side(ctx, s, sides.was).rate);
  const line = (s: (typeof left)[number]): Line => storeLine(ctx, sides, s, null, false);
  return { falling: falls.map(line), other: other.map(line) };
}
