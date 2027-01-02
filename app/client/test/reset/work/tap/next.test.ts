// A tap on a job while other work has the hands puts it at the end of Next (SC23). Only where Next can't take it does the opened card
// say what has them.
import assert from "node:assert/strict";
import { at, row, sheet, tap, up, type Card, type View } from "../tiles";

const busy: Partial<Card> = { one_tap: null, may_queue: true, blocked: { reason: "busy", unmet: [], halves: [], short: [], waits_for: [], unfelt: null } };
const line = { queue_as: "run" } as const;
const run = (card: string): View["queued"][number] => ({ kind: "run", times: 1, before_rules: false, after_job: null, card, name: card, left_s: null, work: 5, done_work: 0, held: null, kept_stores: [], lacks: [] });
const listed: View["queued"][number] = { kind: "tap", card: "x5", name: "card 5", times: 1, before_rules: false, after_job: null, held: null, kept_stores: [], lacks: [], left_s: null, starts_at: null, back_at: null, ready: false, all_day: false, answered: false };
/** x0 has the hands. */
const view = at([line, { ...busy, ...line }, busy, { ...busy, group: "under_way", stage: 2 }, { ...busy, may_queue: false }, busy, { ...busy, no_room: true, ...line },
  { ...busy, share_ask: true, nobody_on: true }, { ...busy, share_ask: true, group: "under_way" }],
  { queued: [run("x0"), listed], queued_on: 0 });
const p = await up(view), { act } = p.server;
p.server.act = async (asked) => { await act.call(p.server, asked); return { kind: "view", view }; };
const kept = [{ kind: "run", times: 1, before_rules: false, card: "x0" }, { kind: "tap", card: "x5", times: 1, before_rules: false }];
const sent = (): unknown[] => p.server.asked.splice(0).map((a) => a.action);
const start = (id: string): string => sheet(p, id).querySelector(".card-start")!.textContent;

for (const [id, entry] of [
  ["x1", { kind: "run", times: 1, before_rules: false, card: "x1" }],
  ["x2", { kind: "tap", card: "x2", times: 1, before_rules: false }],
  ["x3", { kind: "tap", card: "x3", times: 1, before_rules: false }],   // others are on its second stage: that one
  ["x7", { kind: "tap", card: "x7", times: 1, before_rules: false }],   // begun, with nobody on it, and its card has the share's question
  ["x8", { kind: "tap", card: "x8", times: 1, before_rules: false }],   // the same with others on it
] as const) {
  await tap(p, id);
  assert.deepEqual(sent(), [{ kind: "set_queue", queue: [...kept, entry], tapped: false }], id);
  assert.equal(row(p, id).querySelector(".card-more")!.getAttribute("aria-expanded"), "false", `${id}: it doesn't open`);
}

// one that stands there already gets one more on its entry
await tap(p, "x5");
assert.deepEqual(sent(), [{ kind: "set_queue", queue: [kept[0], { kind: "tap", card: "x5", times: 2, before_rules: false }], tapped: false }]);

// where Next can't take it, and where its store is full, a tap opens it
for (const id of ["x4", "x6"]) {
  await tap(p, id);
  assert.deepEqual(sent(), [], id);
  assert.equal(row(p, id).querySelector(".card-more")!.getAttribute("aria-expanded"), "true", id);
  assert.equal(start(id).includes("Your hands are busy"), id === "x4", `${id}: ${start(id)}`);
  sheet(p, id).close();
}

// the opened card's button does what a tap on the row does, and says so
row(p, "x2").querySelector(".card-more")!.click();
assert.equal(start("x2"), "Add to Next");
sheet(p, "x2").querySelector(".card-start .main-button")!.click();
await new Promise((go) => { setTimeout(go, 5); });
assert.deepEqual(sent(), [{ kind: "set_queue", queue: [...kept, { kind: "tap", card: "x2", times: 1, before_rules: false }], tapped: false }]);
