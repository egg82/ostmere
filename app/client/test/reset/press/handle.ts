// A row's ≡ (ui/handle) as a person works it: a drag, its two buttons and the arrow keys.
import { FakeEvent, pointer, type FakeEl } from "../../fake-dom";

export const handleOf = (row: FakeEl): FakeEl | null => row.querySelector(".rule-handle");
const tap = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };
export const key = (row: FakeEl, k: string): void => { handleOf(row)!.dispatchEvent(new FakeEvent("keydown", { key: k })); };

/** Move up and Move down of this row, its menu opened if it is shut. */
export function menuOf(row: FakeEl): FakeEl[] {
  if (handleOf(row)!.getAttribute("aria-expanded") !== "true") tap(handleOf(row)!);
  return row.querySelectorAll(".rule-menu button");
}
export const step = (row: FakeEl, way: -1 | 1): void => { tap(menuOf(row)[way < 0 ? 0 : 1]!); };

/** Rows 100px tall, one under another. */
export const lay = (all: FakeEl[]): void => { all.forEach((r, i) => { r.rect = { ...r.rect, top: i * 100, bottom: i * 100 + 100 }; }); };

/** Takes the row's handle up and carries it to height `y`; the answer lets go there. */
export function carry(row: FakeEl, y: number): () => void {
  const handle = handleOf(row)!;
  handle.dispatchEvent(pointer("pointerdown", 10, 10));
  handle.dispatchEvent(pointer("pointermove", 10, y));
  return () => { handle.dispatchEvent(pointer("pointerup", 10, y)); };
}

/** The row at `from` dragged onto the row at `to`. */
export function drag(all: FakeEl[], from: number, to: number): void {
  lay(all);
  carry(all[from]!, to * 100 + 50)();
}
