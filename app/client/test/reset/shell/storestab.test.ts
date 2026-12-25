// The Stores tab of a wide page (SC46): next after Tasks, with every store's full row, and New is spent there and not under the picture.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload, wait, type Page } from "../page";

type View = Wire["View"];
const got = payload<Wire["Shown"]>("map/all").view;
const [a, b] = got.stores.filter((s) => s.rated && !s.at_place);
const view: View = { ...got, scene: null, stores: got.stores.map((s) => ({ ...s, new: s === a || s === b })) };
assert.ok(a && b, "the fixture has two stores in town");

const ticks: (() => void)[] = [];
const up = (wide: boolean, v = view): Promise<Page> => page(["map/all"], (s) => {
  Object.assign(window, { matchMedia: () => ({ matches: wide, addEventListener: () => undefined }), scrollTo: () => undefined, scrollBy: () => undefined,
    setTimeout: (f: () => void, ms: number) => (ms === 5000 ? ticks.push(f) : setTimeout(f, ms)) });
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => v);
});
const tab = (p: Page, id: string) => p.root.querySelector(`.tab[data-tab="${id}"]`)!;
const go = async (p: Page, id: string): Promise<void> => { tab(p, id).click(); await wait(20); };
const rows = (p: Page): string[] => p.root.querySelectorAll(".tab-page .store-row").map((r) => r.dataset["store"]!).sort();

const p = await up(true);
const order = p.root.querySelectorAll(".tab").map((t) => t.dataset["tab"]);
assert.equal(order[order.indexOf("work") + 1], "stores");
assert.deepEqual([tab(p, "stores").hidden, tab(p, "stores").querySelector(".tab-word")!.textContent], [false, "Stores"]);
assert.equal(tab(p, "stores").querySelector(".tab-new")!.textContent.split(" ")[0], "2", "two are still to be looked at");
assert.equal(p.server.looked.includes(a.store), false, "what stands under the picture spends no New");
await go(p, "town");
assert.equal(p.server.looked.includes(a.store), false, "nor does Town, which lists none on a wide page");

await go(p, "stores");
assert.deepEqual(rows(p), view.stores.filter((s) => s.rated).map((s) => s.store).sort());
assert.deepEqual([p.root.querySelectorAll(".tab-page .news").length, tab(p, "stores").querySelector(".tab-new")!.hidden], [2, true]);
assert.equal(p.server.looked.filter((id) => id === a.store).length, 1);
await go(p, "work");
await go(p, "stores");
assert.equal(p.root.querySelectorAll(".tab-page .news").length, 0, "they were looked at");
assert.equal(p.root.querySelector('.head-tile[data-card="stores"]')!.hidden, true, "the tile is gone where there is the tab");

assert.equal(tab(await up(true, { ...view, stores: [] }), "stores").hidden, true, "no store, no tab");
const narrow = await up(false);
assert.deepEqual([tab(narrow, "stores").hidden, narrow.root.querySelector('.head-tile[data-card="stores"]')!.hidden], [true, false], "one column has its tile");

// an open tab's rows go with the clock, as the line under the strip does
const drains = { ...a, cap: null, untimed: false, empties_at: got.at + 7200, fills_at: null, now: { ...a.now!, value: 7200 * 1000, rate: -1000 } };
const q = await up(true, { ...view, stores: [drains] });
await go(q, "stores");
const says = (): string => q.root.querySelector(".stores-page .store-lasts")!.textContent, before = says(), real = performance.now.bind(performance);
Object.defineProperty(performance, "now", { value: () => real() + 3600 * 1000, writable: true, configurable: true });
for (const tick of ticks.splice(0)) tick();
assert.ok(says() !== before, before);
