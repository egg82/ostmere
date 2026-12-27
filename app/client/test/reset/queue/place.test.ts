// The entry that has the one place before the rules stands on top of Next and says whose job it waits for. It can be taken out, and has
// no handle (914).
import assert from "node:assert/strict";
import type { FakeEl } from "../../fake-dom";
import { wait } from "../page";
import { handleOf } from "../press/handle";
import { at, send, up, type View } from "../work/tiles";

type Row = View["queued"][number];
const job = (card: string, before_rules = false, after_job: { id: string; name: string } | null = null): Row =>
  ({ kind: "run", card, name: card, times: 1, before_rules, after_job, held: null, kept_stores: [], lacks: [], left_s: null, work: 5, done_work: 0 });
const view = (queued: Row[]): View => at([{}, {}, {}], { queued, queued_on: null });
const p = await up(view([job("x0", true, { id: "r", name: "the rule's" }), job("x1"), job("x2")]));
const list = (): FakeEl => p.root.querySelector(".tq-queue-list")!;
const rows = (): FakeEl[] => list().querySelectorAll(".tq-row");
const small = (): string[] => rows().map((r) => r.querySelector("small")!.textContent.trim());
const handles = (): boolean[] => rows().map((r) => handleOf(r) !== null && !handleOf(r)!.hidden);
const line = list().querySelector(".tq-line")!;

assert.equal(line.querySelector(".tq-first")!.textContent, "x0 after the rule's", "folded, the line says it too");
line.click();
assert.deepEqual(small(), ["after the rule's", "", ""]);
assert.deepEqual(handles(), [false, true, true]);

rows()[0]!.querySelector("button.tq-side")!.click();
await wait();
assert.deepEqual(p.server.asked.splice(0).map((a) => a.action),
  [{ kind: "set_queue", queue: ["x1", "x2"].map((card) => ({ kind: "run", card, times: 1, before_rules: false })), tapped: false }]);

// no rule has a job for the hands: only its name
send(p, view([job("x0", true), job("x1"), job("x2")]));
assert.deepEqual([small(), handles()], [["", "", ""], [false, true, true]]);
