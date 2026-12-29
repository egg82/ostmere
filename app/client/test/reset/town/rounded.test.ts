// 774: a store that the view says is rounded up (ui-words, `rounds`) says 0 only when none is left, and its rate is as ever.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { itemsHeld, UNITS_PER_ITEM } from "../../../src/reset/shell/amounts";
import { changed, page, payload } from "../page";

type View = Wire["View"];
const all = payload<Wire["Shown"]>("place/hard").view;
const town = all.stores.filter((s) => s.at_place === null && s.rated);
const room = 18;
// what is there in items, whether it is rounded up, and what is said of it
const cases: [number, boolean, string][] = [[0, true, "0"], [0.1, true, "1"], [1, true, "1"], [1.1, true, "2"], [room, true, String(room)], [1.9, false, "1"]];
assert.ok(town.length >= cases.length, "the fixture has a store for each case");

const view: View = { ...all, stores: all.stores.map((s) => {
  const at = town.indexOf(s);
  if (at < 0 || at >= cases.length) return s;
  const [items, up] = cases[at]!;
  return { ...s, rounded_up: up, cap: room * UNITS_PER_ITEM, now: { since: all.at, value: items * UNITS_PER_ITEM, rate: 0, limit: null } };
}) };

const p = await page(["place/hard"], (s) => {
  Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => undefined }), scrollTo: () => undefined, scrollBy: () => undefined });
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view);
});
p.root.querySelector('.tab[data-tab="stores"]')!.click();
cases.forEach(([items, up, says], at) => {
  const row = p.root.querySelector(`.stores-page .store-row[data-store="${town[at]!.store}"] .store-have`)!;
  assert.ok(new RegExp(`^${says}\\D+${room}`).test(row.textContent!), `${items} held, rounded up ${up}: "${row.textContent}"`);
});

// what a price or a bar counts is what is really there
assert.equal(itemsHeld(1.9 * UNITS_PER_ITEM), "1");
