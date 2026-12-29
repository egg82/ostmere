// A rule's ≡ and the menu it opens under its row: Move up, Move down, Remove (Next's row: no Remove).
import type { Catalog } from "../../game/page/catalog";
import { UI } from "../../game/page/text";
import { menuButton, moveHandle, moveMenu, type Ends } from "../handle/handle";

export interface RuleMenu extends Ends {
  /** Absent for Next's row, which is moved but never removed. */
  remove?: () => void;
}

export function ruleMenu(catalog: Catalog, m: RuleMenu): HTMLElement {
  const remove = m.remove;
  return moveMenu({ up: catalog.text.get(UI.ruleUp), down: catalog.text.get(UI.ruleDown) }, m,
    ...(remove ? [menuButton(catalog.text.get(UI.orderRemove), false, () => remove(), "quiet danger")] : []));
}

/** A row's ≡ (a rule's, or Next's row, `index`). */
export function ruleHandle(label: string, index: number, open: boolean, toggle: () => void, move: (step: -1 | 1) => void): HTMLButtonElement {
  const handle = moveHandle(label, open, toggle, move);
  handle.dataset.rule = String(index);
  return handle;
}
