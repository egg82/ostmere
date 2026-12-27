// The tile's time is the next tap's, or the end of the step that the hands are on. What the whole takes stands in the opened card alone (SC23).
import assert from "node:assert/strict";
import { at, row, sheet, tap, up } from "../tiles";

const view = at([], {});
const bar = { since: view.at, done_ms: 0, gain_ms: 1000, whole_ms: 9_000_000 };
const build = { tap_takes: 2400, rest_takes: 9000, steps: 6, stages: [{ stage: 1, done: false, takes: [], waits: [] }] };
// another's work on x1: it is under way, and the player's hands are not on it
const p = await up(at([{ ...build, step_ends_at: view.at + 90, ready_at: view.at + 9000 }, { ...build, ready_at: view.at + 9000, progress: bar }, build, { ...build, nobody_on: true, progress: { ...bar, gain_ms: 0 } }]));
const foot = (id: string) => row(p, id).querySelector(".card-foot")!.textContent;

assert.equal(foot("x0"), "1m 30s");
assert.deepEqual([foot("x1"), foot("x2"), foot("x3")], ["40 minutes", "40 minutes", "40 minutes"]);
await tap(p, "x2", ".card-more");
assert.ok(sheet(p, "x2").querySelector(".who-when")!.textContent!.includes("About 2h 30m left"));
// a whole that is full minutes is said as minutes, never "40m 0s": nothing counts it down (869)
const short = await up(at([{ ...build, tap_takes: 600, rest_takes: 2400 }]));
await tap(short, "x0", ".card-more");
assert.ok(sheet(short, "x0").querySelector(".who-when")!.textContent!.includes("About 40 minutes left"));
