// Fill, bar and raised are each their own (SC23): filled while it is worked on, a bar as far as the work has come, which stands
// still with nobody on it, and raised where a press starts it or takes the work up again.
import assert from "node:assert/strict";
import { wait, type Page } from "../../page";
import { at, price, row, sheet, tap, up, type Card, type View } from "../tiles";

const worked = { group: "under_way", ready_at: 9e9, progress: { since: 0, done_ms: 0, gain_ms: 1, whole_ms: 100000 }, one_tap: null, work: 100 } as const;
const left = { group: "under_way", nobody_on: true, progress: { since: 0, done_ms: 40000, gain_ms: 0, whole_ms: 100000 }, work: 100 } as const;
const line = { queue_as: "run", one_tap: null, group: "under_way", ready_at: 9e9, work: 100 } as const;
const held = { reason: "busy", unmet: [], halves: [], short: [], waits_for: [], unfelt: null };
/** Filled, has a bar, raised: every one of the eight. */
const CASES: [string, Partial<Card>, [boolean, boolean, boolean]][] = [
  ["a line's run that a press would take the hands to", { ...line, progress: { since: 0, done_ms: 40000, gain_ms: 0, whole_ms: 100000 } }, [true, true, true]],
  ["under way by a tap", worked, [true, true, false]],
  ["a card that a press starts", {}, [false, false, true]],
  ["worked on with no time to it", { ...line, work: 0 }, [true, false, true]],
  ["away with a party", { group: "under_way", back_at: 9e9, work: 0, one_tap: null }, [true, false, false]],
  ["left, and a press takes it up", left, [false, true, true]],
  ["left, and nothing takes it up now", { ...left, one_tap: null }, [false, true, false]],
  ["can't start", { one_tap: null, price: [price("roots", 3, 0)] }, [false, false, false]],
];
const has = (p: Page, id: string, name: string): boolean => row(p, id).classList.contains(name);
const bar = (p: Page, id: string) => row(p, id).querySelector(".card-fill");
let p = await up(at(CASES.map(([, card]) => card)));
for (const [n, [what, , want]] of CASES.entries()) {
  const id = `x${n}`;
  assert.deepEqual([has(p, id, "running"), bar(p, id) !== null, has(p, id, "ready")], want, what);
}

// the bar of one left alone stands at the share that is done; one being worked on moves
assert.deepEqual([bar(p, "x5")!.classList.contains("still"), row(p, "x5").querySelector(".card-track")!.style["--done"]], [true, "0.4"]);
assert.equal(bar(p, "x1")!.classList.contains("still"), false);

// that nobody is on it is in the details and not on the row, whose line of what it is good for stays
const mine: View["queued"][number] = { kind: "tap", card: "x9", name: "other", times: 1, before_rules: false, after_job: null, held: null, kept_stores: [], lacks: [], left_s: null, starts_at: null, back_at: null, ready: false, all_day: false, answered: false };
p = await up(at([{ ...left, upside: "Warmer nights.", gives: [] }, { ...left, one_tap: null, may_queue: true, opens_at: 60 }], { queued: [mine] }));
const said = (id: string, on: string): string => row(p, id).querySelector(on)!.textContent;
assert.deepEqual([said("x0", ".card-upside"), said("x0", ".card-foot"), row(p, "x0").querySelector(".card-upside")!.hidden], ["Warmer nights.", "", false]);
await tap(p, "x0", ".card-more");
assert.ok(sheet(p, "x0").textContent.includes("Nobody is working on this"), "the details say it");
// one that no press takes up is flat with "When ready", which asks for the stage under way
assert.deepEqual([has(p, "x1", "unready"), row(p, "x1").querySelector(".card-queue")!.hidden], [true, false]);
row(p, "x1").querySelector(".card-queue")!.click();
await wait(5);
assert.deepEqual(p.server.asked.at(-1)!.action, { kind: "set_queue", queue: [{ kind: "tap", card: "x9", times: 1, before_rules: false }, { kind: "tap", card: "x1", times: 1 , before_rules: false}], tapped: false });

// a line of the mix that waits for the hands is flat with "When ready" too, and goes in as a run
p = await up(at([{ queue_as: "run", one_tap: null, blocked: held, may_queue: true, opens_at: 60 }]));
assert.deepEqual([has(p, "x0", "ready"), has(p, "x0", "running"), row(p, "x0").querySelector(".card-queue")!.hidden], [false, false, false]);
row(p, "x0").querySelector(".card-queue")!.click();
await wait(5);
assert.deepEqual(p.server.asked.at(-1)!.action, { kind: "set_queue", queue: [{ kind: "run", times: 1, before_rules: false, card: "x0" }], tapped: false });

// a press on one left alone takes it up, one that asks for a setting too
p = await up(at([{ ...left, settings: [{} as Card["settings"][number]] }]));
const asked = p.server.asked.length;
await tap(p, "x0");
assert.deepEqual([p.server.asked.length - asked, p.server.asked.at(-1)!.action], [1, { kind: "send", card: "x0", person_ids: [] }]);
