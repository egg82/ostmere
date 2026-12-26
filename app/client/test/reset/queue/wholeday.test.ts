// A job that has the player's whole day is read in Next and not acted on (SC78): its time left, no button, and it stays where it
// stands while the others are moved.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { cardFirst } from "../../../src/reset/queue/entries";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { changed, page, payload, wait } from "../page";

import { drag, handleOf, menuOf, step } from "../press/handle";
const got = payload<Wire["Shown"]>("thirty_cards");
const first = got.view;
const tap = (card: string, name: string, all_day = false): Wire["View"]["queued"][number] => ({ kind: "tap", card, name, until_stages: 1, lacks: [], all_day });
const queue = [tap("c02", "Sweep"), tap("c01", "Climb", true), tap("c03", "Mend")];
const at = (v: Wire["View"], on: number, left: number): Wire["View"] => ({
  ...v, queued: queue, queued_on: on, cards: v.cards.map((c) => (c.card === "c01" ? { ...c, ready_at: v.at + left, back_at: null, nobody_on: false } : c)),
});

const p = await page(["thirty_cards"]);
const rows = (): FakeEl[] => p.root.querySelectorAll(".tq-queue-list .tq-row");
const draw = async (left: number): Promise<void> => {
  p.held.take(changed(got, (v) => at(v, 1, left)));
  await wait();
};
await draw(3 * 3600);

const fixed = rows()[1]!;
assert.equal(fixed.querySelectorAll("button").length, 0, "nothing to press, by eye or by ear");
assert.equal(fixed.querySelector(".tq-name")!.textContent, "Climb");
const time = (): string => fixed.querySelector(".tq-on")!.textContent;
assert.ok(/^About .+ left$/.test(time()), time());
const before = time();
await draw(3600);
assert.equal(rows()[1], fixed, "the same row");
assert.ok(time() !== before, "it counts down");

// by its handle: the others are moved among themselves, past the place that is taken
assert.deepEqual(rows().map((r) => handleOf(r) !== null), [true, false, true], "no handle on the one that stays");
const mend = rows()[0]!;
assert.deepEqual(menuOf(mend).map((b) => [b.textContent, b.disabled]), [["Move up", true], ["Move down", false]]);
step(mend, 1);
assert.equal(fakeDocument.activeElement, handleOf(mend), "the keyboard stays with the one that moved");
await wait();
const sent = p.server.asked.at(-1)!.action;
assert.ok(sent.kind === "set_queue");
assert.deepEqual(sent.queue.map((e) => (e.kind === "tap" ? e.card : e.kind)), ["c03", "c01", "c02"]);
const asked = p.server.asked.length;
await draw(3600);
drag(rows(), 0, 1);
await wait();
assert.equal(p.server.asked.length, asked + 1, "dragged over the one that stays, it lands past it");
const dragged = p.server.asked.at(-1)!.action;
assert.ok(dragged.kind === "set_queue");
assert.deepEqual(dragged.queue.map((e) => (e.kind === "tap" ? e.card : e.kind)), ["c03", "c01", "c02"]);

// one that goes before all others goes before all that can be moved
const late = first.cards.find((c) => c.card === "c04")!;
for (const [fixedAt, order] of [[0, ["c01", "c04", "c02"]], [1, ["c04", "c01", "c02"]]] as const) {
  const queued = fixedAt === 0 ? [queue[1]!, queue[0]!] : [queue[0]!, queue[1]!];
  const made = cardFirst({ ...first, queued }, { ...late, queue_as: "tap" }, false);
  assert.ok(made?.kind === "set_queue");
  assert.deepEqual(made.queue.map((e) => (e.kind === "tap" ? e.card : e.kind)), order);
}
