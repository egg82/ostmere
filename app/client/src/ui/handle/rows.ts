// The rows of a list the player orders, each with its handle: dragged, moved from its menu or by the arrow keys, always to
// the place of another row named by its key. A row that can't be moved has no handle, and its room stays empty.
// While a drag is on the list isn't drawn again, so no other row can come under the finger; the drop is by key, so it
// moves the row that was taken up, or nothing.
import { el, reducedMotion, setText } from "../dom";
import { RowDrag } from "./drag";
import { glide } from "./glide";
import { moveHandle, moveMenu } from "./handle";

export interface MoveList {
  readonly root: HTMLElement;
  labels(): { handle: string; up: string; down: string };
  /** The row `key` takes the place of the row `to`. */
  move(key: string, to: string): void;
  /** The row `key` goes one place up or down from where it is by then: for a list that is drawn again only once a move is
   * answered, so the row beside it on screen may be stale. */
  step?(key: string, way: -1 | 1): void;
  /** Runs it now, or once the press that is on is over. */
  later(run: () => void): void;
}

export interface Grip {
  /** The room at the row's left. */
  readonly cell: HTMLElement;
  /** Goes under the row. */
  readonly menu: HTMLElement;
  /** Null: this row can't be moved. */
  draw(key: string | null): void;
}

export interface Moves {
  grip(row: HTMLElement): Grip;
  /** True while a drag is on: nothing is to be drawn now, and `draw` runs once it is over. */
  holds(draw: () => void): boolean;
  /** After the rows are drawn: which menu is open, and which way each can go. */
  drawn(): void;
}

export function moveRows(list: MoveList): Moves {
  const grips = new WeakMap<HTMLElement, () => void>();
  let open: string | null = null;
  let held: (() => void) | null = null;
  // its own rows only: the rules have Next's list inside them
  const rows = (): HTMLElement[] => [...list.root.querySelectorAll<HTMLElement>("[data-move]")].filter((r) => grips.has(r));
  const rowOf = (key: string): HTMLElement | null => rows().find((r) => r.dataset["move"] === key) ?? null;
  const beside = (key: string, step: -1 | 1): string | undefined => {
    const all = rows(), at = all.findIndex((r) => r.dataset["move"] === key);
    return at < 0 ? undefined : all[at + step]?.dataset["move"];
  };
  const drawn = (): void => { for (const r of rows()) grips.get(r)!(); };
  const release = (): void => {
    const run = held;
    held = null;
    if (run) list.later(run);
  };

  /** The rows slide from where they stood. */
  const slid = (change: () => void): void => {
    const tops = new Map(reducedMotion() ? [] : rows().map((r) => [r, r.getBoundingClientRect().top]));
    change();
    drawn();
    glide([...tops].map(([r, top]) => ({ nodes: [r], dy: top - r.getBoundingClientRect().top })).filter((m) => m.dy !== 0), list.root);
  };
  const move = (key: string, to: string): void => { slid(() => { list.move(key, to); }); };
  const step = (key: string, way: -1 | 1): void => {
    if (list.step) { slid(() => { list.step!(key, way); }); return; }
    const to = beside(key, way);
    if (to !== undefined) move(key, to);
  };

  const drag = new RowDrag<string>({
    root: list.root,
    ghostIn: () => list.root.parentElement ?? document.body,
    row: rowOf,
    places: (key) => {
      const all = rows(), from = all.findIndex((r) => r.dataset["move"] === key);
      return from < 0 ? null : { from, rows: all.map((r, i) => [r, i] as const) };
    },
    dropped: (key, target) => {
      const to = target.dataset["move"]!;
      const run = held;
      held = null;
      run?.();   // what the drag held back is drawn first, so the move is made on the list as it now is
      move(key, to);
    },
    ended: release,
    pressed: release,
  });

  return {
    drawn,
    holds: (draw) => {
      if (!drag.active) return false;
      held = draw;
      return true;
    },
    grip: (row) => gripOf(row, {
      list, drag, grips, rowOf, beside, step, many: () => rows().length > 1,
      toggle: (key) => { open = open === key ? null : key; drawn(); },
      isOpen: (key) => open === key,
    }),
  };
}

interface Shared {
  list: MoveList;
  drag: RowDrag<string>;
  grips: WeakMap<HTMLElement, () => void>;
  rowOf(key: string): HTMLElement | null;
  beside(key: string, way: -1 | 1): string | undefined;
  step(key: string, way: -1 | 1): void;
  many(): boolean;
  toggle(key: string): void;
  isOpen(key: string): boolean;
}

function gripOf(row: HTMLElement, { list, drag, grips, rowOf, beside, step, many, toggle, isOpen }: Shared): Grip {
  const cell = el("span", "row-grip"), menu = el("div", "row-menu");
  let key = "";
  const go = (way: -1 | 1): void => {
    step(key, way);
    rowOf(key)?.querySelector<HTMLElement>(".rule-handle")?.focus();
  };
  const handle = moveHandle("", false, () => { toggle(key); }, go);
  drag.attach(handle, () => key);
  // built once: a list that is drawn again under an open menu keeps the button that the keyboard is on
  const items = moveMenu({ up: "", down: "", cls: "quiet-button" }, { first: false, last: false, move: go });
  const [up, down] = [...items.children] as [HTMLButtonElement, HTMLButtonElement];
  menu.hidden = true;
  grips.set(row, () => {
    const labels = list.labels(), shown = isOpen(key) && many();
    handle.hidden = !many();   // alone, it can't be moved
    handle.setAttribute("aria-label", labels.handle);
    handle.setAttribute("aria-expanded", String(shown));
    menu.hidden = !shown;
    if (!shown) { menu.replaceChildren(); return; }
    setText(up, labels.up);
    setText(down, labels.down);
    up.disabled = beside(key, -1) === undefined;
    down.disabled = beside(key, 1) === undefined;
    if (menu.firstElementChild !== items) menu.replaceChildren(items);
    if ([up, down].some((b) => b.disabled && b === document.activeElement)) handle.focus();
  });
  return {
    cell,
    menu,
    draw: (to) => {
      if (to === null) {
        delete row.dataset["move"];
        cell.replaceChildren();
        menu.hidden = true;
        menu.replaceChildren();
        return;
      }
      key = row.dataset["move"] = to;
      if (handle.parentElement !== cell) cell.append(handle);
    },
  };
}
