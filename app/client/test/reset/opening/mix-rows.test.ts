// A card that the player's mix has the hands on shows its bar and its time, as a tapped one does, and its Start, which has the hands do it once.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const base = payload<Wire["Shown"]>("first_day");
const card = (id: string, on: Partial<Wire["Card"]>): Wire["Card"] => ({ ...base.view.cards[0]!, card: id, name: id, changes: [], group: "could_start", ready_at: null, done_work: null, matters: "nothing", work: 6, queue_as: "run", one_tap: null, blocked: null, settings: [], most: 0, ...on });
const p: Page = await page(["first_day"], (server) => {
  const cards = [card("mixed", { matters: "time_left", done_work: 3, ready_at: base.view.at + 9 }), card("idle", {}), card("next", {})];
  server.open = () => Promise.resolve({ ...base, view: { ...base.view, queued: [{ kind: "tap" as const, card: "next", name: "next", until_stages: 1 }], queued_on: null, cards } });
});
const row = (n: number): FakeEl => p.root.querySelectorAll(".work-card")[n]!;
const start = (n: number): boolean => !row(n).querySelector(".card-go")!.hidden;
const bar = (n: number): boolean => !row(n).querySelector(".card-bar")!.hidden;

assert.deepEqual([start(0), bar(0)], [true, true], "the mix has the hands on it");
assert.equal(row(0).querySelector(".card-fact")!.textContent, "9s");
assert.equal(row(0).querySelector(".card-bar")!.style.getPropertyValue("--done"), "0.5", "half its work is done, though at a share it takes nine more seconds");
assert.deepEqual([start(1), bar(1)], [true, false], "nothing is on the other");
assert.deepEqual([start(2), row(2).querySelector(".card-queue")!.hidden], [false, false], "one that waits in Next says that in Start's place");
row(0).querySelector(".card-go")!.click();
await wait();
assert.deepEqual(p.server.asked.map((a) => a.action), [{ kind: "set_queue", queue: [{ kind: "run", card: "mixed" }, { kind: "tap", card: "next", until_stages: 1 }], tapped: true }], "one tap, as from the opened card");
