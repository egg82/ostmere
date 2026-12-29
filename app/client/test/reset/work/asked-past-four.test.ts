// With more than four asks the tile has the short ones first, and "+n" last for the n it doesn't show (SC23).
import assert from "node:assert/strict";
import { at, price, row, up, type Card } from "./tiles";

async function lines(card: Partial<Card>): Promise<string[]> {
  const p = await up(at([card]));
  return row(p, "x0").querySelectorAll(".card-need").map((n) => n.textContent.split(" ")[0]!);
}
const have = [price("p1", 1, 9), price("p2", 1, 9), price("p3", 5, 0), price("p4", 1, 9), price("p5", 5, 0)];

assert.deepEqual(await lines({ price: have.slice(0, 4) }), ["p1", "p2", "p3", "p4"], "four are all there, in their order");
assert.deepEqual(await lines({ price: have }), ["p3", "p5", "p1", "p2", "+1"]);
assert.deepEqual(await lines({ price: [...have, price("p6", 1, 9)], unmet_need: "w7" }), ["p3", "p5", "w7", "p1", "+3"], "what it waits for is short too");
