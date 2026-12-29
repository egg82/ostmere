// Hours of work, places and carts have an amount and no rate, and are no store (format.md, `comes_by`): no list of stores has them.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { canMake } from "../../../src/reset/mixes/rules/rulechoices";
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
  p.root.querySelector(`.tab[data-tab="${wide ? "stores" : "town"}"]`)!.click();
  const listed = p.root.querySelectorAll(wide ? ".stores-page .store-row" : ".place-page .store-row").map((r) => r.dataset["store"]!);
  assert.deepEqual([...listed].sort(), view.stores.filter((s) => s.rated).map((s) => s.store).sort(), wide ? "the Stores tab of a wide page" : "Town on a phone");
}

assert.ok(canMake(all), "the fixture has what a rule can wait on");
assert.equal(canMake({ ...view, rule_needs: [], stores: view.stores.map((s) => ({ ...s, rated: false })) }), false, "a rule needs a store or a need");
