// What a store's row shows and leads to (SC46): the wasting words stand where the rate stands, jobs stand before the other sources and lead to
// their row in the mix, and a still store that starts to move is a button of its own kind. What carts take of a store a load at a time is
// in the rate that the row writes (667).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { fakeDocument, FakeEvent, type FakeEl } from "../../fake-dom";
import { changed, page, wait } from "../page";

const press = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };
let moving = false, given = false;

const change = (view: Wire["View"]): Wire["View"] => {
  const got = structuredClone(view);
  const [wasting, fed, still, carted, over] = ["s04", "s01", "s03", "s02", "s05"].map((id) => got.stores.find((s) => s.store === id)!);
  const ITEM = 3_600_000;
  Object.assign(over!, { cap: 36 * ITEM, sources: [{ source: null, name: "Eating", rate: -50 }], fills_at: null, empties_at: null });
  Object.assign(over!.now!, { since: got.at, value: 82 * ITEM, rate: -50, limit: 36 * ITEM });
  Object.assign(carted!.now!, { rate: 2000, limit: carted!.cap });
  Object.assign(carted!, { carted: -4000, fills_at: null, empties_at: got.at + 3600 });
  Object.assign(wasting!, { cap: wasting!.now!.value });
  Object.assign(wasting!.now!, { rate: 0, limit: wasting!.cap });
  fed!.sources = [{ source: null, name: "Eating", rate: -50 }, ...fed!.sources.filter((s) => s.source === "c01")];
  Object.assign(still!, { sources: [], wants: [], made_by: given ? still!.made_by : [], fills_at: null, empties_at: null });
  Object.assign(still!.now!, { rate: moving ? -2000 : 0 });
  return got;
};
const p = await page(["largest_mix"], (server) => {
  const open = server.open.bind(server);
  server.open = async () => changed(await open(), change);
});
press(p.root.querySelector('.tab[data-tab="town"]')!);
await wait();
const row = (id: string): FakeEl => p.root.querySelector(`.store-row[data-store="${id}"]`)!;

const wasting = row("s04");
assert.ok(/an hour wasted$/.test(wasting.querySelector(".store-rate")!.textContent), "the words stand where the rate stands");
assert.ok(wasting.querySelector(".store-rate")!.classList.contains("full"), "with their mark");
assert.equal(wasting.querySelector(".store-lasts")!.textContent, "");

assert.ok(/^\u2212/.test(row("s02").querySelector(".store-rate")!.textContent), "the amount rises between carts, and the rate written is less than none");
assert.ok(row("s02").querySelector(".store-lasts")!.classList.contains("falling"));

assert.ok(!row("s03").querySelector("button"), "a still store with nothing under it is no button");
given = true;
await p.actions.open();
await wait(20);
assert.ok(row("s03").querySelector("button.store-turn"), "one that a job gives opens, still or not (1107)");
moving = true;
await p.actions.open();
await wait(20);
assert.ok(p.root.querySelector('.store-still .store-row[data-store="s03"] button.store-turn.down'), "once it moves it is one where it stood, of the still kind");

assert.equal(row("s05").querySelector(".store-have")!.textContent, "82 / 36", "past its room it says what is there");
assert.equal(row("s05").querySelector(".store-level")!.style.getPropertyValue("--full"), "100%", "and the bar is full, no further");

press(row("s01").querySelector(".store-top")!);
const lines = row("s01").querySelectorAll(".rate-source");
assert.deepEqual(lines.map((l) => l.classList.contains("to")), [true, false], "the job first");
press(lines[0]!.querySelector("button")!);
await wait();
assert.equal(fakeDocument.activeElement?.closest("[data-part]")?.dataset["part"], "mix:m1", "the row of its mix that holds it has the keyboard");
