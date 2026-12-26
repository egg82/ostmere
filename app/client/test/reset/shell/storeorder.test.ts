// The list of stores (SC46): the order its rows stand in, taken when it is opened or come back to and when a mix or a rule is saved, never
// by itself; a still store that starts to move, which keeps its place; and on a phone the fold over many still ones.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { UPRIGHT } from "../../../src/ui/layout";
import { fakeDocument, FakeEvent, type FakeEl } from "../../fake-dom";
import { changed, page, until, type Page } from "../page";

type View = Wire["View"];
type Store = Wire["Store"];
const HOUR = 3600;
const UNIT = 3600000;

let narrow = false;
let move: (stores: Store[], view: View) => void = () => undefined;

/** A town store that nothing changes, holding 12 of 400. */
const still = (s: Store): Store => Object.assign(s, { sources: [], wants: [], went_out: [], fills_at: null, empties_at: null, new: false,
  now: { ...s.now!, value: 12 * UNIT, rate: 0, limit: null }, cap: 400 * UNIT });
const set = (s: Store, rate: number, more: Partial<Store> = {}, value = 12 * UNIT): void => {
  Object.assign(still(s), { sources: [{ source: null, name: "Eating", rate }], ...more });
  Object.assign(s.now!, { rate, value });
};

const change = (got: View): View => {
  const view = structuredClone(got);
  view.stores = view.stores.filter((s) => s.at_place === null).map(still);
  const [rises, risesSooner, wastes, falls, fallsSooner, out, rests] = view.stores;
  const full = 400 * UNIT;
  set(rises!, 100, { fills_at: view.at + 20 * HOUR });
  set(risesSooner!, 100, { fills_at: view.at + 10 * HOUR });
  set(wastes!, 0, {}, full);
  set(falls!, -100, { empties_at: view.at + 20 * HOUR });
  set(fallsSooner!, -100, { empties_at: view.at + 10 * HOUR });
  set(out!, -100, {}, 0);
  set(rests!, 0);
  view.days[0]!.full = [{ card: "c00", store: wastes!.store, name: "C", one: null, wasted: 1 }];
  move(view.stores, view);
  return view;
};

const up = async (): Promise<Page> => {
  const p = await page(["head/hard"], (server) => {
    Object.assign(window, { matchMedia: (q: string) => ({ get matches() { return narrow && q === UPRIGHT; }, addEventListener: () => undefined }) });
    const open = server.open.bind(server);
    server.open = async () => changed(await open(), change);
  });
  p.root.querySelector('.head-tile[data-card="stores"]')!.click();
  return p;
};
const ids = (p: Page, list: string): string[] => p.root.querySelectorAll(`.stores-panel ${list} > .store-row`).map((r) => r.dataset["store"]!);
const row = (p: Page, id: string): FakeEl => p.root.querySelector(`.stores-panel .store-row[data-store="${id}"]`)!;
const again = async (p: Page, drawn: () => boolean): Promise<void> => { await p.actions.open(); await until(drawn); assert.ok(drawn()); };

const FIRST = ["s05", "s04", "s03", "s02", "s01", "s00", "s06"];
const STILL = ["s07", "s08", "s09", "s10", "s11", "s12", "s13", "s14"];
let p = await up();
assert.deepEqual(ids(p, ".store-list"), FIRST, "empty and drawn on, falling, wasting, rising, the rest");
assert.deepEqual(ids(p, ".store-still"), STILL);

// the one that rose is out now and drawn on, and a still one starts to fall: each stays where it was
move = (stores) => { set(stores[0]!, -100, {}, 0); set(stores[9]!, -2000, { empties_at: stores[9]!.now!.since + 6 * HOUR }); };
await again(p, () => row(p, "s00").querySelector(".store-lasts")!.textContent === "empty");
assert.deepEqual(ids(p, ".store-list"), FIRST, "never by itself");
assert.deepEqual(ids(p, ".store-still"), STILL, "a still store that moves keeps its place");
const turn = row(p, "s09").querySelector("button.store-turn")!;
assert.ok(turn, "and is a button at once");
turn.click();
assert.equal(row(p, "s09").querySelector(".rate-list > li")!.className, "rate-own", "its time and rate come first");
assert.equal(row(p, "s09").querySelector(".rate-own")!.textContent, "empty in 6 hours \u22122 an hour");

// come back to, the order is taken anew
turn.click();
const tile = p.root.querySelector('.head-tile[data-card="stores"]')!;
tile.click();
move = (stores) => { set(stores[0]!, -100, {}, 0); };
await again(p, () => row(p, "s09").querySelector("button") === null);
tile.click();
assert.deepEqual(ids(p, ".store-list").slice(0, 2), ["s00", "s05"]);

// and when a rule is saved
move = (stores) => { set(stores[0]!, 100, { fills_at: stores[0]!.now!.since + HOUR }); };
await again(p, () => row(p, "s00").querySelector(".store-lasts")!.textContent !== "empty");
assert.equal(ids(p, ".store-list")[0], "s00", "not by what only the clock or the town does");
move = (stores, view) => { set(stores[0]!, 100, { fills_at: stores[0]!.now!.since + HOUR }); view.days[0]!.rules = [{ kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" }]; };
await again(p, () => ids(p, ".store-list")[0] === "s05");
assert.deepEqual(ids(p, ".store-list"), ["s05", "s04", "s03", "s02", "s00", "s01", "s06"]);

// a page that was hidden takes it anew too
move = (stores) => { set(stores[0]!, -100, {}, 0); };
Object.assign(document, { visibilityState: "hidden" });
fakeDocument.fire(new FakeEvent("visibilitychange"), false);
Object.assign(document, { visibilityState: "visible" });
await again(p, () => ids(p, ".store-list")[0] === "s00");

// a phone folds more than twelve still stores of a place into one line, New said on it for one inside
narrow = true;
const fold = (q: Page): FakeEl => q.root.querySelector(".stores-panel .store-more")!;
const list = (q: Page): FakeEl => q.root.querySelector(".stores-panel .store-still")!;
move = (stores) => { for (const s of stores.slice(0, 2)) still(s); stores[12]!.new = true; };
p = await up();
assert.equal(ids(p, ".store-still").length, 10);
assert.ok(fold(p).hidden && !list(p).hidden, "ten stand open");
move = (stores) => { for (const s of stores.slice(0, 5)) still(s); stores[12]!.new = true; };
p = await up();
assert.equal(ids(p, ".store-still").length, 13);
assert.ok(!fold(p).hidden && list(p).hidden);
assert.equal(fold(p).textContent, "13 more stores New");
assert.equal(fold(p).getAttribute("aria-expanded"), "false");
fold(p).click();
assert.ok(!list(p).hidden && fold(p).getAttribute("aria-expanded") === "true");
narrow = false;
p = await up();
assert.ok(fold(p).hidden && !list(p).hidden, "a wide page never folds");

// one that rises now and is to run out between two carts stands by that time, which is the one its row says (707)
move = (stores) => { set(stores[1]!, 100, { empties_at: stores[1]!.now!.since + 15 * HOUR }); };
p = await up();
assert.equal(row(p, "s01").querySelector(".store-lasts")!.textContent, "empty in 15 hours");
assert.deepEqual(ids(p, ".store-list"), ["s05", "s04", "s01", "s03", "s02", "s00", "s06"]);
