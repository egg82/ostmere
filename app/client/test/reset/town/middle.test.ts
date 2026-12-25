// The middle column of a wide page is the place the player looks at (SC76): a place's page opened shows that place's picture
// there, and closed, the town's is back. No store stands under it (SC46).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import type { FixtureServer } from "../../../fixtures/reset-server";
import { changed, page, payload, wait, type Page } from "../page";

type View = Wire["View"];
/** The place's picture has two of the people, so that it can be told from the town's. */
const apart = (v: View): View => ({ ...v, places: v.places.map((q) => (q.place === "l1" ? { ...q, picture: { ...q.picture!, figures: q.picture!.figures.slice(0, 2) } } : q)) });
const view = apart(payload<Wire["Shown"]>("place/hard").view);
const there = (id: string): string[] => view.places.find((p) => p.place === id)!.picture!.figures.map((f) => f.person).sort();

const middle = (p: Page): { stores: string[]; people: string[] } => ({
  stores: p.root.querySelector(".left")!.querySelectorAll(".store-row").map((r) => r.dataset["store"]!).sort(),
  people: p.root.querySelectorAll(".scene-box .figure-tap").map((b) => b.dataset["person"]!).sort(),
});
const town = { stores: [], people: view.picture!.figures.map((f) => f.person).sort() };
const mill = { stores: [], people: there("l1") };
assert.ok(JSON.stringify(mill) !== JSON.stringify(town));

const wideWindow = (s: FixtureServer): void => {
  const { open } = s;
  s.open = async () => changed(await open.call(s), apart);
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
const mapped = apart(payload<Wire["Shown"]>("map/all").view);
p = await page(["map/all"], wideWindow);
p.root.querySelector(`.tab[data-tab="map"]`)!.click();
await wait(20);
p.root.querySelector(`.map-marks [data-place="l1"]`)!.click();
await wait(20);
assert.deepEqual(middle(p).stores, []);
assert.deepEqual(middle(p).people, mapped.places.find((q) => q.place === "l1")!.picture!.figures.map((f) => f.person).sort());
await back();
assert.deepEqual(middle(p).stores, []);

// by the list on the map's tab, the same
p.root.querySelector(`.place-row[data-place="l1"]`)!.click();
await wait(20);
assert.ok(p.root.querySelector(".visit-page"), "the place's page is open");
assert.deepEqual(middle(p).stores, []);
