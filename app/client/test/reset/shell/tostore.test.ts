// What leads to a store on a wide page (SC46): its row on the Stores tab, open and with the keyboard on it, and Back to where the player was.
// In one column the stores over the page open as they did.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";

type View = Wire["View"];
type Store = Wire["Store"];
const got = payload<Wire["Shown"]>("map/all").view;
const all = got.stores.filter((s) => s.rated && !s.at_place && s.now);
const moves = all[0]!, still = all[1]!;
const now = (s: Store, more: Partial<Store>, rate: number): Store => ({ ...s, wants: [], went_out: [], ...more, now: { ...s.now!, rate, value: 1 } });
const view = (to: string): View => ({
  ...got, scene: null, home: [], ended: [], talk: [], goal: { ...got.goal!, leads: { to: "store", id: to } },
  stores: [now(moves, { sources: [{ source: "x", name: "a source", rate: 100 }] as Store["sources"] }, 100), now(still, { sources: [] }, 0)],
});

const up = (wide: boolean): Promise<Page> => page(["map/all"], (s) => {
  Object.assign(window, { matchMedia: () => ({ matches: wide, addEventListener: () => undefined }), scrollTo: () => undefined, scrollBy: () => undefined });
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view(moves.store));
});
const tabUp = (p: Page): string => p.root.querySelector('.tab[aria-current="page"]')!.dataset["tab"]!;
const opened = (p: Page): FakeEl[] => p.root.querySelectorAll('.tab-page .store-row [aria-expanded="true"]');
/** Presses the goal, which leads to this store. */
const link = async (p: Page, to = moves): Promise<void> => {
  p.held.take({ kind: "view", view: view(to.store) } as Wire["Shown"]);
  await wait(20);
  p.root.querySelector("button.goal-line")!.click();
  await wait(20);
};
const back = async (p: Page): Promise<void> => { p.root.querySelector(".trail-bar button")!.click(); await wait(20); };

const p = await up(true);
await link(p);
assert.equal(tabUp(p), "stores");
assert.deepEqual(opened(p).map((b) => b.closest(".store-row")!.dataset["store"]), [moves.store]);
assert.equal(fakeDocument.activeElement, opened(p)[0], "the keyboard is on it");
await link(p);
assert.equal(opened(p).length, 1, "tapped again it stays open");
await link(p, still);
assert.equal(fakeDocument.activeElement!.dataset["store"], still.store, "one that nothing changes has no button, and its row has the keyboard");
await back(p);
assert.equal(tabUp(p), "work", "a link on the tab itself was no step");

// from a place's page, which is left and come back to
p.root.querySelector('.tab[data-tab="map"]')!.click();
await wait(20);
p.root.querySelector('.map-marks [data-place="l1"]')!.click();
await wait(20);
await link(p);
assert.deepEqual([tabUp(p), p.root.querySelector(".visit-page")], ["stores", null]);
await back(p);
assert.deepEqual([tabUp(p), p.root.querySelector(".visit-page") !== null], ["map", true], "the place's page is back");

const narrow = await up(false);
await link(narrow);
assert.equal(tabUp(narrow), "work");
assert.equal(narrow.root.querySelector('.head-tile[data-card="stores"]')!.getAttribute("aria-expanded"), "true");
