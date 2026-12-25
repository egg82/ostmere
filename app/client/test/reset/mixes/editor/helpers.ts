// How a test reads and works the mix editor: its rows, of which one is open, and the list behind the mix's name.
import assert from "node:assert/strict";
import { FakeEvent, type FakeEl } from "../../../fake-dom";
import type { Page } from "../../page";

export const all = (p: Page, selector: string): FakeEl[] => p.root.querySelectorAll(selector);
export const one = (p: Page, selector: string): FakeEl => { const n = p.root.querySelector(selector); assert.ok(n, `no ${selector}`); return n; };
export const press = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };
export const button = (p: Page, says: string): FakeEl => all(p, "button").find((b) => b.textContent === says)!;

/** The jobs' rows, without idle time and the stores after them. */
export const rows = (p: Page): FakeEl[] => all(p, "li.mt[data-part]");
const isOpen = (row: FakeEl): boolean => row.classList.contains("open");
export const nameIn = (row: FakeEl): string => row.querySelector(isOpen(row) ? ".mt-name > span" : ".mt-tap > span")!.textContent;
export const names = (p: Page): string[] => rows(p).map(nameIn);
/** The share a row shows now: the open one's is in its field, a closed one says it, after what it was where that differs. */
export const shareIn = (row: FakeEl): string => (isOpen(row)
  ? `${String(Reflect.get(row.querySelector(".row-share")!, "value"))}%`
  : row.querySelector(".mt-r > span > .change > b")!.textContent);
export const shares = (p: Page): string[] => rows(p).map(shareIn);
export const openAt = (p: Page): number => rows(p).findIndex(isOpen);
export const open = (p: Page, i: number): FakeEl => {
  if (openAt(p) !== i) press(rows(p)[i]!.querySelector(".mt-tap")!);
  return rows(p)[i]!;
};
/** Plus or minus on a row, which is opened first. */
export const nudge = (p: Page, i: number, way: "more" | "less"): void => { press(open(p, i).querySelector(`.row-${way}`)!); };
export const type = (p: Page, i: number, to: string): void => {
  const field = open(p, i).querySelector(".row-share")!;
  Object.assign(field, { value: to });
  field.dispatchEvent(new FakeEvent("change"));
};
export const idle = (p: Page): string | null => all(p, ".mt.idle b")[0]?.textContent ?? null;

export const adding = (p: Page): boolean => !one(p, ".mt-offer").hidden;
/** Presses the first tile, with "Add job" first where the tiles are not out. */
export const add = (p: Page): string => {
  if (!adding(p)) press(one(p, ".mt-add"));
  const tile = all(p, ".mix-tile")[0]!, name = tile.querySelector(".tile-name")!.textContent;
  press(tile);
  return name;
};
export const save = (p: Page): FakeEl => one(p, ".mt-foot > .main-button");
export const undo = (p: Page): void => { press(one(p, ".mt-undo")); };
/** A button of More's sheet, which is opened first. */
export const fromMore = (p: Page, says: string): void => {
  press(one(p, ".mt-more-open"));
  press(one(p, ".mt-sheet").querySelectorAll("button").find((b) => b.textContent === says)!);
};

/** The mix being edited, as the head names it. */
export const headName = (p: Page): string => one(p, ".mt-mix > .th-name").textContent;
export const listed = (p: Page): string[] => all(p, ".mix-head .tq-row").map((r) => r.querySelector(".tq-name")!.textContent);
/** Edit, in the head's list, on the mix of this name. */
export const edit = (p: Page, name: string): void => {
  press(one(p, ".mt-mix"));
  press(all(p, ".mix-head .tq-row").find((r) => r.querySelector(".tq-name")!.textContent === name)!.querySelector(".tq-side")!);
};
/** "New mix" at the foot of the head's list. */
export const newMix = (p: Page): void => {
  press(one(p, ".mt-mix"));
  press(one(p, ".mix-head .mix-new"));
};
