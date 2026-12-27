// An opened card's line of a store that is short and filling says when there will be enough for this price, and nothing where it isn't filling (SC23).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { payload } from "../../page";
import { at, price, sheet, tap, up } from "../tiles";

const base = payload<Wire["Shown"]>("thirty_cards").view;
const UNIT = 3_600_000, HOUR = 3600;
const store = (name: string, have: number, rate: number): Wire["Store"] => ({
  ...base.stores[0]!, store: name, name, cap: 40 * UNIT, fills_at: base.at + 9 * HOUR, empties_at: null, untimed: false, carted: 0,
  now: { since: base.at, value: have * UNIT, rate: rate * 1000, limit: 40 * UNIT },
});
// 4 of 10 roots, filling at 3 an hour; the clay is as short and stands
const p = await up(at([{ price: [price("roots", 10, 4), price("clay", 10, 4)], one_tap: null }], { at: base.at, stores: [store("roots", 4, 3), store("clay", 4, 0)] }));
await tap(p, "x0", ".card-more");
const lines = sheet(p, "x0").querySelectorAll(".price-row.short").map((r) => r.textContent);

assert.equal(lines.length, 2);
assert.ok(lines[0]!.includes("enough in 2 hours"), lines[0]);
assert.ok(!lines.join().includes("full in"), lines.join());
assert.ok(!lines[1]!.includes("enough in"), lines[1]);
