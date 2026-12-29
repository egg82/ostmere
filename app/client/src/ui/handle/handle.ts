// The ≡ at the left of a row in a list the player orders, and the menu it opens: Move up, Move down, and whatever the list adds.
import { el, tapFeedback } from "../dom";

export interface Ends {
  first: boolean;
  last: boolean;
  move(step: -1 | 1): void;
}

export function menuButton(label: string, disabled: boolean, act: () => void, cls = "quiet"): HTMLButtonElement {
  const b = el("button", cls, label);
  b.type = "button";
  b.disabled = disabled;
  b.addEventListener("click", act);
  return b;
}

export function moveMenu(labels: { up: string; down: string; cls?: string }, m: Ends, ...more: HTMLElement[]): HTMLElement {
  const menu = el("div", "rule-menu");
  menu.append(menuButton(labels.up, m.first, () => m.move(-1), labels.cls), menuButton(labels.down, m.last, () => m.move(1), labels.cls), ...more);
  return menu;
}

/** A tap toggles its menu, ArrowUp / ArrowDown move the row. */
export function moveHandle(label: string, open: boolean, toggle: () => void, move: (step: -1 | 1) => void): HTMLButtonElement {
  const handle = el("button", "rule-handle", "≡");
  handle.type = "button";
  handle.setAttribute("aria-label", label);
  handle.setAttribute("aria-expanded", String(open));
  handle.addEventListener("click", () => { tapFeedback(); toggle(); });
  handle.addEventListener("keydown", (e) => {
    const step = e.key === "ArrowUp" ? -1 : e.key === "ArrowDown" ? 1 : 0;
    if (step === 0) return;
    e.preventDefault();
    move(step);
  });
  return handle;
}
