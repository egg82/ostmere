// A row that is short is flat: a press on it opens it, and asks for nothing (SC23).
import assert from "node:assert/strict";
import { at, price, row, sheet, tap, up, type Card } from "../tiles";

const short: Partial<Card> = { one_tap: null, price: [price("wood", 2, 5), price("stone", 4, 1)] };
for (const card of [short, { ...short, queue_as: "run", progress: { since: 0, done_ms: 0, gain_ms: 0, whole_ms: 1 }, blocked: { reason: null, unmet: [], halves: [], short: [{ store: "stone", name: "stone", one: null, units: 1 }], waits_for: [], unfelt: null } } satisfies Partial<Card>]) {
  const p = await up(at([card, {}]));
  const press = row(p, "x0").querySelector(".card-tap")!;
  assert.deepEqual([press.getAttribute("role"), row(p, "x0").classList.contains("ready"), row(p, "x0").querySelectorAll(".card-need").map((n) => n.classList.contains("short"))], [null, false, [false, true]]);
  await tap(p, "x0");
  assert.ok(sheet(p, "x0").open);
  assert.deepEqual(p.server.asked, []);
}
