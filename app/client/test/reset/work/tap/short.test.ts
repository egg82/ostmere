// A tap on a tile that is short marks the tile and what is short on it, and sends nothing (SC23).
import assert from "node:assert/strict";
import { at, price, row, sheet, tap, up, type Card } from "../tiles";

const short: Partial<Card> = { one_tap: null, price: [price("wood", 2, 5), price("stone", 4, 1)] };
for (const card of [short, { ...short, queue_as: "run", done_work: 0, blocked: { reason: null, unmet: [], halves: [], short: [{ store: "stone", name: "stone", one: null, units: 1 }], waits_for: [] } } satisfies Partial<Card>]) {
  const p = await up(at([card, {}]));
  const marked = (): [boolean, boolean[], boolean] => [
    row(p, "x0").classList.contains("tap-failed"),
    row(p, "x0").querySelectorAll(".card-need").map((n) => n.classList.contains("fail-mark")),
    row(p, "x1").classList.contains("tap-failed"),
  ];
  assert.deepEqual(marked(), [false, [false, false], false]);
  await tap(p, "x0");
  assert.deepEqual(marked(), [true, [false, true], false]);
  assert.ok(!sheet(p, "x0").open);
  assert.deepEqual(p.server.asked, []);
}
