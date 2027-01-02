// Next's row among the day's rules (SC75): in the player's own day, where the player puts it and else right before
// otherwise, because that is when its turn comes.
import { el } from "../../../ui/dom";
import { queueList } from "../../queue/list";
import type { Moves } from "../../../ui/handle/rows";
import type { ScreenContext } from "../../shell/screen";
import { NEXT, nextIn, nextSays, type Entry, type Shown } from "./shown";

/** The rows' nodes, with Next's among them where it is there. */
export function nextRow(ctx: ScreenContext, moves: Moves): (seen: Shown, all: Entry[], rows: HTMLElement[]) => HTMLElement[] {
  const queue = queueList(ctx, true), next = el("li", "rule-next"), grip = moves.grip(next);
  next.append(grip.cell, queue.node, grip.menu);
  return (seen, all, rows) => {
    const own = seen.day.owner === seen.view.days[0]!.owner;
    if (own) queue.draw(seen.view, true, nextSays(ctx, seen));
    if (!own || queue.node.hidden) {
      next.remove();
      return rows;
    }
    grip.draw(typeof seen.day.under_next === "number" ? String(NEXT) : null);   // a server of the image before this one can't move it
    const at = rows.length - all.length + nextIn(seen, all);   // counted from the end: the row for jobs with one place may be before it
    return [...rows.slice(0, at), next, ...rows.slice(at)];
  };
}
