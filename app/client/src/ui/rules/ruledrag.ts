// Dragging in the Rules tab (docs/design/opening-screen/rules-tab.md, "The Rules tab"): a rule's ≡ to another place among the
// rules drawn with it (the hands' rules, or the town's).
import type { View } from "../../api/types";
import { RowDrag } from "../handle/drag";

/** The dragged rule's index. */
export type Dragged = { rule: number };

/** The tab a drag runs in. */
export interface DragHost {
  readonly root: HTMLElement;
  view(): View | null;
  /** The rules drawn together with rule `rule`, in order: the places it can be dropped. */
  group(view: View, rule: number): number[];
  /** Let go on `target`, a rule's row. */
  dropped(what: Dragged, target: HTMLElement): void;
  /** The drag is over, dropped or not: the tab redraws. */
  ended(): void;
}

export class RuleDrag extends RowDrag<Dragged> {
  /** `attr`: the data attribute that numbers the draggable rows (`data-rule` for rules). */
  constructor(host: DragHost, attr = "rule") {
    super({
      root: host.root,
      row: (what) => host.root.querySelector<HTMLElement>(`.rules-row[data-${attr}="${what.rule}"]`),
      places: (what) => {
        const view = host.view();
        if (!view) return null;
        const group = host.group(view, what.rule);
        const rows = [...host.root.querySelectorAll<HTMLElement>(`.rules-row[data-${attr}]`)].filter((r) => group.includes(Number(r.dataset[attr])));
        return { from: group.indexOf(what.rule), rows: rows.map((r) => [r, group.indexOf(Number(r.dataset[attr]))] as const) };
      },
      dropped: (what, target) => { if (host.view()) host.dropped(what, target); },
      ended: () => host.ended(),
    });
  }
}
