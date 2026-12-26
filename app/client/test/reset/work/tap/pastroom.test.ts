// A load that goes in whole is said whole, past the room; one that stops at it is said cut; and what comes down from past a
// room is read again as it gets there (847).
import assert from "node:assert/strict";
import { turned } from "../../../../src/reset/head/rates";
import { at, row, sheet, tap, up, type Card, type View } from "../tiles";

const ITEM = 3_600_000;
const like = (await up(at([]))).held.view!.stores[0]!;
const meals = (have: number, more: Partial<View["stores"][number]> = {}): View["stores"][number] => ({
  ...like, store: "meals", name: "meals", at_place: null, rated: true, cap: 36 * ITEM, fills_at: null, empties_at: null, untimed: false, sources: [], split: [], wolves: null,
  now: { since: 0, value: have * ITEM, rate: 0, limit: null }, ...more });
const load = (whole: string[]): Partial<Card> => ({ gives: [{ id: "meals", name: "meals" }], makes: [{ store: "meals", name: "meals", one: null, units: 30 * ITEM }], makes_whole: whole, one_tap: null });

async function said(whole: string[], have: number, opened = false): Promise<string[]> {
  const p = await up(at([load(whole)], { stores: [meals(have)] }));
  if (opened) await tap(p, "x0");
  return (opened ? sheet(p, "x0").querySelectorAll(".price-n") : row(p, "x0").querySelectorAll(".card-give, .card-full")).map((n) => {
    n.querySelectorAll(".heard-only").forEach((h) => { h.remove(); });
    return n.textContent;
  });
}

assert.deepEqual(await said(["meals"], 30), ["meals 30 → 60 / 36"]);
assert.deepEqual(await said(["meals"], 60), ["meals 60 → 90 / 36"], "no word of room for what goes in anyway");
assert.deepEqual(await said([], 30), ["meals 30 → 36 / 36"]);
assert.deepEqual(await said([], 60), ["meals", "full"]);
assert.deepEqual(await said(["meals"], 60, true), ["60 → 90 / 36"]);
assert.deepEqual(await said([], 60, true), [""]);

/** What stands under the store's name in the open card: how it goes. */
async function under(whole: string[]): Promise<string> {
  const p = await up(at([load(whole)], { stores: [meals(60)] }));
  await tap(p, "x0");
  return sheet(p, "x0").querySelectorAll(".price-goes").map((n) => n.textContent).join("");
}

assert.equal(await under(["meals"]), "", "no word of room under a load that goes in anyway");
assert.equal(await under([]), "full");

const AT = (await up(at([]))).held.view!.at;
const past = (await up(at([], { stores: [meals(60, { now: { since: AT, value: 60 * ITEM, rate: -1000, limit: 36 * ITEM } })] }))).held.view!;
const there = AT + (60 - 36) * ITEM / 1000;
assert.deepEqual([turned(past, there - 1), turned(past, there)], [false, true]);
