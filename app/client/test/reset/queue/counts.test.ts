// The same job several times in a row is one row with its count (SC23): Remove takes one off that waits, and the row with the last.
// The one under way stays on top with no handle, and with nothing waiting has no Remove. What an answer picked stays as it is.
import assert from "node:assert/strict";
import type { FakeEl } from "../../fake-dom";
import { wait } from "../page";
import { handleOf } from "../press/handle";
import { at, send, up, type View } from "../work/tiles";

type Row = View["queued"][number];
const job = (card: string, times: number, more: Partial<Extract<Row, { kind: "tap" }>> = {}): Row =>
  ({ kind: "tap", card, name: card, times, before_rules: false, after_job: null, held: null, kept_stores: [], lacks: [], left_s: null, starts_at: null, back_at: null, ready: false, all_day: false, answered: false, ...more });
const view = (queued: Row[], on: number | null = 0): View => at([{}, {}, {}, {}], { queued, queued_on: on });
const p = await up(view([job("x0", 3), job("x1", 2), job("x2", 1, { answered: true }), job("x3", 1)]));
const list = (): FakeEl => p.root.querySelector(".tq-queue-list")!;
const rows = (): FakeEl[] => list().querySelectorAll(".tq-row");
const names = (): string[] => rows().map((r) => r.querySelector(".tq-name")!.textContent);
const can = (): [boolean, boolean][] => rows().map((r) => [r.querySelector("button.tq-side") !== null, handleOf(r) !== null && !handleOf(r)!.hidden]);
const sent = (): unknown[] => p.server.asked.splice(0).map((a) => (a.action.kind === "set_queue" ? a.action.queue.map((e) => (e.kind === "mix" ? "mix" : `${e.card}*${e.times}`)).join(" ") : a.action.kind));
list().querySelector(".tq-line")!.click();

assert.deepEqual(names(), ["x0 ×2", "x1 ×2", "x2", "x3"]);
assert.deepEqual(can(), [[true, false], [true, true], [false, false], [true, true]]);

/** A server that takes each list and shows it back. */
let now = view([job("x0", 3), job("x1", 2), job("x2", 1, { answered: true }), job("x3", 1)]);
const act = p.server.act.bind(p.server);
p.server.act = async (asked) => {
  await act(asked);
  if (asked.action.kind === "set_queue") now = view(asked.action.queue.map((e) => (e.kind === "mix" ? job("", 1) : job(e.card, e.times, { answered: e.card === "x2" }))));
  return { kind: "view", view: now };
};

// three presses before an answer, on a row with two waiting: two are taken, and the running one stays
for (let i = 0; i < 3; i++) rows()[0]!.querySelector("button.tq-side")?.click();
await wait();
assert.deepEqual(sent(), ["x0*2 x1*2 x2*1 x3*1", "x0*1 x1*2 x2*1 x3*1"]);
assert.deepEqual([names()[0], can()[0]], ["x0", [false, false]]);

// a row that waits loses one a press, and goes with the last
rows()[1]!.querySelector("button.tq-side")!.click();
rows()[1]!.querySelector("button.tq-side")!.click();
rows()[1]!.querySelector("button.tq-side")?.click();
await wait();
assert.deepEqual(sent(), ["x0*1 x1*1 x2*1 x3*1", "x0*1 x2*1 x3*1"]);
send(p, view([job("x0", 1), job("x1", 4)], null));
assert.deepEqual([names(), can()], [["x0", "x1 ×4"], [[true, true], [true, true]]], "nobody is on either");
