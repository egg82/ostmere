// The page says there is nothing to do only when no card is on it and no place on it has work that goes on.
import assert from "node:assert/strict";
import type { View } from "../../../src/reset/shell/screen";
import { changed, page } from "../page";

const says = async (keep: (card: View["cards"][number]) => boolean): Promise<[boolean, number]> => {
  const p = await page(["thirty_cards"], (s) => {
    const { open } = s;
    s.open = async () => changed(await open.call(s), (v) => ({ ...v, cards: v.cards.filter(keep) }));
  });
  return [p.root.querySelector(".work-empty")!.textContent !== "", p.root.querySelectorAll(".to-place").length];
};

assert.deepEqual(await says(() => false), [true, 0]);
assert.deepEqual(await says((c) => c.group === null && c.at_place !== null), [false, 1]);
assert.deepEqual(await says(() => true), [false, 1]);
