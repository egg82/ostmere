// A closed row says of each store that the job moves what there is now and what there will be after, with the limit where it gives (SC23).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { at, price, row, up, type Card, type View } from "../tiles";

const ITEM = 3_600_000;
const like = (await up(at([]))).held.view!.stores[0]!;
const store = (name: string, have: number | null, cap: number | null, more: Partial<View["stores"][number]> = {}): View["stores"][number] => ({
  ...like, store: name, name, at_place: null, rated: true, cap: cap === null ? null : cap * ITEM, fills_at: null, empties_at: null, untimed: false, sources: [], split: [], wolves: null,
  now: have === null ? null : { since: 0, value: have * ITEM, rate: 0, limit: null }, ...more });
const made = (name: string, n: number): Partial<Card> => ({ gives: [{ id: name, name }], makes: [{ store: name, name, one: null, units: n * ITEM }] });
const taken = (name: string, need: number, have: number, laid = 0): Wire["Price"] => ({ ...price(name, need, have), laid_units: laid * ITEM });
/** What the eye reads: a screen reader has "now" and "after" besides. */
async function read(card: Partial<Card>, ...stores: View["stores"]): Promise<string[]> {
  const p = await up(at([{ gives: [], ...card }], { stores }));
  return row(p, "x0").querySelectorAll(".card-need, .card-give, .card-full").map((n) => {
    n.querySelectorAll(".heard-only").forEach((h) => { h.remove(); });
    return n.textContent;
  });
}

assert.deepEqual(await read({ price: [taken("roots", 3, 11)], ...made("smoked", 2) }, store("roots", 11, 24), store("smoked", 2, 12)), ["roots 11 → 8", "smoked 2 → 4 / 12"]);
assert.deepEqual(await read({ price: [taken("roots", 12, 5)] }, store("roots", 5, 24)), ["roots 5 / 12"], "short: what there is of what it asks, and no after");
assert.deepEqual(await read(made("smoked", 5), store("smoked", 9, 12)), ["smoked 9 → 12 / 12"], "no more than there is room for");
assert.deepEqual(await read(made("smoked", 5), store("smoked", 12, 12)), ["smoked", "full"], "a full store has no arrow before it");
assert.deepEqual(await read(made("beds", 1), store("beds", 2, null)), ["beds 2 → 3"], "nothing limits it");
assert.deepEqual(await read({ gives: [{ id: "smoked", name: "smoked" }], makes: [] }, store("smoked", 2, 12)), ["→ smoked"], "how much isn't sure");
// what lies by the job was taken from the store before
assert.deepEqual(await read({ price: [taken("wood", 7, 25, 5)] }, store("wood", 20, 20)), ["wood 20 → 18"]);
assert.deepEqual(await read({ price: [taken("wood", 5, 25, 5)] }, store("wood", 20, 20)), [], "all of it lies by the job: the closed row leaves it to the opened card");
assert.deepEqual(await read({ price: [taken("wood", 5, 9)] }), ["wood 9 → 4"], "no row of its own for that store");
assert.deepEqual(await read({ price: [{ ...taken("wood", 5, 9), have_units: null }] }, store("wood", null, null)), ["wood 5"], "nobody has counted");

const heard = await up(at([made("smoked", 2)], { stores: [store("smoked", 2, 12)] }));
assert.equal(row(heard, "x0").querySelector(".card-give")!.textContent.replace(/\s+/g, " "), "smoked now 2 → after 4 / 12");
