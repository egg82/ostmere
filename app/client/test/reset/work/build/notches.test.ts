// A bar that a tap fills has a mark at each step's end, evenly and 48 at most, before it is begun too (898). An everyday job's has none.
import assert from "node:assert/strict";
import { at, row, up } from "../tiles";

const bar = { since: 0, done_ms: 1000, gain_ms: 0, whole_ms: 6000 };
const p = await up(at([{ steps: 6 }, { steps: 96, progress: bar }, { steps: null, progress: bar }, { steps: 1 }]));
const marks = (id: string) => row(p, id).querySelectorAll(".card-notches").map((n) => n.style.getPropertyValue("--steps"));

assert.deepEqual(marks("x0"), ["6"], "not begun, and marked already");
assert.deepEqual(marks("x1"), ["48"]);
assert.ok(row(p, "x1").querySelector(".card-fill"), "the marks stand over the fill, not in its place");
assert.deepEqual([...marks("x2"), ...marks("x3")], []);
