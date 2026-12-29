// An opened card has a row for each store that the job moves: now and after, and under it when it is empty or full as things go (SC23).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { at, price, sheet, tap, up, type Card, type View } from "../tiles";

const ITEM = 3_600_000, HOUR = 3600;
const view = (await up(at([]))).held.view!, like = view.stores[0]!;
/** `hourly`: items an hour. */
const store = (name: string, have: number, cap: number | null, hourly = 0, more: Partial<View["stores"][number]> = {}): View["stores"][number] => ({
  ...like, store: name, name, at_place: null, rated: true, cap: cap === null ? null : cap * ITEM, fills_at: null, empties_at: null, sources: [], split: [], wolves: null,
  now: { since: view.at, value: have * ITEM, rate: (hourly * ITEM) / HOUR, limit: null }, ...more });
const made = (name: string, n: number): Partial<Card> => ({ gives: [{ id: name, name }], makes: [{ store: name, name, one: null, units: n * ITEM }] });

async function read(card: Partial<Card>, ...stores: View["stores"]): Promise<string[]> {
  const p = await up(at([{ work: 0, gives: [], ...card }], { stores }));
  await tap(p, "x0", ".card-more");
  return sheet(p, "x0").querySelectorAll(".price-row").map((n) => {
    n.querySelectorAll(".heard-only").forEach((h) => { h.remove(); });
    return n.children.map((c) => c.textContent).filter((t) => t !== "").join(" | ");
  });
}

assert.deepEqual(await read({ price: [price("roots", 3, 11)], ...made("smoked", 2) }, store("roots", 11, 24, -2, { empties_at: view.at + 11 * HOUR / 2 }), store("smoked", 2, 12)),
  ["roots | 11 → 8 | empty in 6 hours−2 an hour", "smoked | 2 → 4 / 12 | steady"]);
assert.deepEqual(await read(made("smoked", 2), store("smoked", 2, 12, 5, { fills_at: view.at + 2 * HOUR })), ["smoked | 2 → 4 / 12 | full in 2 hours+5 an hour"], "a card that takes nothing has its row too");
assert.deepEqual(await read(made("smoked", 2), store("smoked", 12, 12, 5)), ["smoked | full+5 an hour"], "full is said once");
assert.deepEqual(await read(made("smoked", 2), store("smoked", 12, 12)), ["smoked | full"], "one that stands still has no rate");
assert.deepEqual(await read({ gives: [{ id: "smoked", name: "smoked" }], makes: [] }, store("smoked", 2, 12)), ["smoked | steady"], "how much isn't sure");
assert.deepEqual(await read({ price: [price("wood", 5, 9)] }), ["wood | 9 → 4"], "no row of its own for that store");
assert.deepEqual(await read({ price: [price("roots", 3, 11)], ...made("roots", 1) }, store("roots", 11, 24)), ["roots | 11 → 8 | steady", "roots | 11 → 12 / 24"], "both ways: the forecast once");

// the bar is there for what is short alone
const p = await up(at([{ work: 0, gives: [], price: [price("roots", 12, 6), price("wood", 1, 9)] }], { stores: [store("roots", 6, 24), store("wood", 9, 24)] }));
await tap(p, "x0", ".card-more");
assert.deepEqual(sheet(p, "x0").querySelectorAll(".price-row").map((n) => [n.className, n.querySelectorAll(".pile").length]), [["price-row short", 1], ["price-row", 0]]);
// the row and its name are kept as the numbers move
const name = sheet(p, "x0").querySelector(".price-name")!;
p.held.take({ kind: "view", view: at([{ work: 0, gives: [], price: [price("roots", 12, 7), price("wood", 1, 9)] }], { stores: [store("roots", 7, 24), store("wood", 9, 24)] }) } as Wire["Shown"]);
assert.equal(sheet(p, "x0").querySelector(".price-name"), name);
assert.equal(sheet(p, "x0").querySelector(".price-n")!.textContent, "7 / 12");
