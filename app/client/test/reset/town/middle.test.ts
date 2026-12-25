// The middle column of a wide page is the place the player looks at (SC76): a place's page opened shows that place's picture and
// stores there, and closed, the town's are back.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const view = payload<Wire["Shown"]>("place/hard").view;
const heldAt = (id: string | null): string[] => view.stores.filter((s) => (s.at_place?.id ?? null) === id).map((s) => s.store).sort();
const there = (id: string): string[] => view.places.find((p) => p.place === id)!.picture!.figures.map((f) => f.person).sort();

const middle = (p: Page): { stores: string[]; people: string[] } => ({
  stores: p.root.querySelectorAll(".low .store-row").map((r) => r.dataset["store"]!).sort(),
  people: p.root.querySelectorAll(".scene-box .figure-tap").map((b) => b.dataset["person"]!).sort(),
});
// the town's has every place's
const town = { stores: view.stores.map((s) => s.store).sort(), people: view.picture!.figures.map((f) => f.person).sort() };
const mill = { stores: heldAt("l1"), people: there("l1") };
assert.ok(JSON.stringify(mill) !== JSON.stringify(town));

const wideWindow = (): void => {
  Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => undefined }), scrollTo: () => undefined, scrollBy: () => undefined });
};
let p = await page(["place/hard"], wideWindow);
assert.deepEqual(middle(p), town);

const back = async (): Promise<void> => { p.root.querySelector(".visit-page .foot-bar button")!.click(); await wait(20); };
const opened = async (from: FakeEl): Promise<void> => {
  from.click();
  await wait(20);
  assert.ok(p.root.querySelector(".visit-page"), "the place's page is open");
  assert.deepEqual(middle(p), mill);
  await back();
  assert.deepEqual(middle(p), town);
};

// by a card's place
await opened(p.root.querySelectorAll(".to-place").find((b) => b.textContent.includes(view.places.find((q) => q.place === "l1")!.name))!);

// by the map's mark, on a save with a map
const mapped = payload<Wire["Shown"]>("map/all").view;
p = await page(["map/all"], wideWindow);
p.root.querySelector(`.tab[data-tab="map"]`)!.click();
await wait(20);
p.root.querySelector(`.map-marks [data-place="l1"]`)!.click();
await wait(20);
assert.deepEqual(middle(p).stores, mapped.stores.filter((s) => s.at_place?.id === "l1").map((s) => s.store).sort());
assert.deepEqual(middle(p).people, mapped.places.find((q) => q.place === "l1")!.picture!.figures.map((f) => f.person).sort());
await back();
assert.deepEqual(middle(p).stores, mapped.stores.map((s) => s.store).sort());

// by the list on the map's tab, the same
p.root.querySelector(`.place-row[data-place="l1"]`)!.click();
await wait(20);
assert.ok(p.root.querySelector(".visit-page"), "the place's page is open");
assert.deepEqual(middle(p).stores, mapped.stores.filter((s) => s.at_place?.id === "l1").map((s) => s.store).sort());
