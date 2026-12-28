// Next's row among the day's rules (SC75): in the player's own day, right before otherwise, because that is when its turn comes.
import { el } from "../../../ui/dom";
import { queueList } from "../../queue/list";
import type { ScreenContext } from "../../shell/screen";
import { nextSays, type Entry, type Shown } from "./shown";

/** The rows' nodes, with Next's among them where it is there. */
export function nextRow(ctx: ScreenContext): (seen: Shown, all: Entry[], rows: HTMLElement[]) => HTMLElement[] {
  const queue = queueList(ctx, true), next = el("li", "rule-next");
  next.append(queue.node);
  return (seen, all, rows) => {
    const own = seen.day.owner === seen.view.days[0]!.owner;
    if (own) queue.draw(seen.view, true, nextSays(ctx, seen));
    if (!own || queue.node.hidden) {
      next.remove();
      return rows;
    }
    const other = all.findIndex((e) => e.rule.when?.kind === "otherwise");
    const at = other < 0 ? rows.length : rows.length - all.length + other;   // counted from the end: otherwise is last
    return [...rows.slice(0, at), next, ...rows.slice(at)];
  };
}
