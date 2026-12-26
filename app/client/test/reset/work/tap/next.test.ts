// A tap on a job while other work has the hands puts it at the end of Next (SC23). Only where Next can't take it does the opened card
// say what has them.
import assert from "node:assert/strict";
import { at, row, sheet, tap, up, type Card, type View } from "../tiles";

const busy: Partial<Card> = { one_tap: null, may_queue: true, blocked: { reason: "busy", unmet: [], halves: [], short: [], waits_for: [], unfelt: null } };
const line = { queue_as: "run" } as const;
const run = (card: string): View["queued"][number] => ({ kind: "run", card, name: card, work: 5, done_work: 0, held: null, lacks: [] });
const listed: View["queued"][number] = { kind: "tap", card: "x5", name: "card 5", until_stages: 1, held: null, lacks: [], all_day: false };
/** x0 has the hands. */
const view = at([line, { ...busy, ...line }, busy, { ...busy, group: "under_way", stage: 2 }, { ...busy, may_queue: false }, busy, { ...busy, no_room: true, ...line }],
  { queued: [run("x0"), listed], queued_on: 0 });
const p = await up(view), { act } = p.server;
p.server.act = async (asked) => { await act.call(p.server, asked); return { kind: "view", view }; };
const kept = [{ kind: "run", card: "x0" }, { kind: "tap", held: null, card: "x5", until_stages: 1 }];
const sent = (): unknown[] => p.server.asked.splice(0).map((a) => a.action);
const start = (id: string): string => sheet(p, id).querySelector(".card-start")!.textContent;

for (const [id, entry] of [
  ["x1", { kind: "run", card: "x1" }],
  ["x2", { kind: "tap", held: null, card: "x2", until_stages: 1 }],
  ["x3", { kind: "tap", held: null, card: "x3", until_stages: 2 }],   // others are on its second stage: that one
] as const) {
  await tap(p, id);
  assert.deepEqual(sent(), [{ kind: "set_queue", queue: [...kept, entry], tapped: false }], id);
  assert.equal(row(p, id).querySelector(".card-more")!.getAttribute("aria-expanded"), "false", `${id}: it doesn't open`);
}

// where Next can't take it, where it stands there already, and where its store is full, a tap opens it
for (const id of ["x4", "x5", "x6"]) {
  await tap(p, id);
  assert.deepEqual(sent(), [], id);
  assert.equal(row(p, id).querySelector(".card-more")!.getAttribute("aria-expanded"), "true", id);
  assert.equal(start(id).includes("Your hands are busy"), id === "x4", `${id}: ${start(id)}`);
  sheet(p, id).close();
}

// the opened card's button does what a tap on the row does, and says so
row(p, "x2").querySelector(".card-more")!.click();
assert.equal(start("x2"), "When ready");
sheet(p, "x2").querySelector(".card-start .main-button")!.click();
await new Promise((go) => { setTimeout(go, 5); });
assert.deepEqual(sent(), [{ kind: "set_queue", queue: [...kept, { kind: "tap", held: null, card: "x2", until_stages: 1 }], tapped: false }]);
