// Hours of work, places and carts have an amount and no rate, and are no store (format.md, `comes_by`): no list of stores has them.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { canMake } from "../../../src/reset/mixes/rules/rulenew";
import { changed, page, payload } from "../page";

type View = Wire["View"];
const all = payload<Wire["Shown"]>("place/hard").view;
const town = all.stores.filter((s) => s.at_place === null && s.rated);
assert.ok(town.length > 1);
const hours = town[0]!.store;
const view: View = { ...all, stores: all.stores.map((s) => (s === town[0] ? { ...s, rated: false } : s)) };

for (const wide of [true, false]) {
  const p = await page(["place/hard"], (s) => {
    Object.assign(window, { matchMedia: () => ({ matches: wide, addEventListener: () => undefined }), scrollTo: () => undefined, scrollBy: () => undefined });
    const { open } = s;
    s.open = async () => changed(await open.call(s), () => view);
  });
  if (!wide) p.root.querySelector('.tab[data-tab="town"]')!.click();
  const listed = p.root.querySelectorAll(wide ? ".low .store-row" : ".place-page .store-row").map((r) => r.dataset["store"]!);
  assert.deepEqual(listed, town.slice(1).map((s) => s.store), wide ? "the middle of a wide page" : "Town on a phone");
}

const day = view.days.find((d) => canMake(all, d));
assert.ok(day, "the fixture has a day that a rule can be made for");
assert.equal(canMake({ ...view, stores: view.stores.map((s) => ({ ...s, rated: false })) }, day), false, "a rule needs a store");
