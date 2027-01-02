// A card that the player's mix has the hands on shows its bar and its time, as a tapped one does, and a tap on it takes the hands (SC23).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const base = payload<Wire["Shown"]>("first_day");
const card = (id: string, on: Partial<Wire["Card"]>): Wire["Card"] => ({ ...base.view.cards[0]!, card: id, name: id, changes: [], group: "could_start", ready_at: null, progress: null, matters: "nothing", work: 6, queue_as: "run", one_tap: null, blocked: null, settings: [], most: 0, ...on });
const p: Page = await page(["first_day"], (server) => {
  const cards = [card("mixed", { matters: "time_left", progress: { since: base.view.at, done_ms: 3000, gain_ms: 334, whole_ms: 6000 }, ready_at: base.view.at + 9 }), card("idle", {}), card("next", {})];
  server.open = () => Promise.resolve({ ...base, view: { ...base.view, queued: [{ kind: "tap" as const, card: "next", name: "next", times: 1, before_rules: false, after_job: null, held: null, kept_stores: [], lacks: [], left_s: null, starts_at: null, back_at: null, ready: false, all_day: false, answered: false }], queued_on: null, cards } });
});
const row = (n: number): FakeEl => p.root.querySelectorAll(".work-card")[n]!;
const ready = (n: number): boolean => row(n).classList.contains("ready");
const bar = (n: number): boolean => row(n).querySelector(".card-fill") !== null;

assert.deepEqual([row(0).classList.contains("running"), ready(0), bar(0)], [true, true, true], "the mix has the hands on it: it is filled, and a tap starts it still");
assert.equal(row(0).querySelector(".card-foot")!.textContent, "9s");
assert.equal(row(0).querySelector(".card-track")!.style.getPropertyValue("--done"), "0.5", "half its work is done, though at a share it takes nine more seconds");
assert.deepEqual([ready(1), bar(1)], [true, false], "nothing is on the other");
assert.deepEqual(row(2).querySelector(".card-queue")!.hidden, false, "one that waits in Next says that");
// the server takes each and leaves the view as it is
const opened = await p.server.open();
p.server.act = async (body) => { p.server.asked.push(body); return opened; };
row(2).querySelector(".card-tap")!.click();
await wait();
assert.equal(p.server.asked.length, 1, "and a tap on it asks for one more");
row(0).querySelector(".card-tap")!.click();
await wait();
assert.deepEqual(p.server.asked.at(-1)!.action, { kind: "set_queue", queue: [{ kind: "run", times: 1, before_rules: false, card: "mixed" }, { kind: "tap", card: "next", times: 1, before_rules: false }], tapped: true });
