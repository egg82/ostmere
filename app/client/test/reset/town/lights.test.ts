// A fire's light in a picture: it dips and comes back, never further than today's, and is still under reduced motion.
import assert from "node:assert/strict";
import { DIPS, Lights } from "../../../src/reset/scene/lights";

const wants = { reduced: false }, page = { shown: true };
let due: (() => void)[] = [];
Object.assign(globalThis, {
  matchMedia: () => ({ matches: wants.reduced }),
  window: { setTimeout: (fn: () => void) => due.push(fn), clearTimeout: () => { due = []; }, matchMedia: () => ({ matches: wants.reduced }) },
});
let clock = 0;
Object.defineProperty(performance, "now", { value: () => clock });
const light = { style: { opacity: "" }, get isConnected() { return page.shown; } };
const run = (): number[] => Array.from({ length: 60 }, () => { clock += 70; const now = due; due = []; now.forEach((fn) => { fn(); }); return Number(light.style.opacity); });

new Lights().show([light]);
const levels = run();
assert.ok(new Set(levels).size > 10, "it varies");
assert.ok(Math.min(...levels) >= 1 - DIPS && Math.max(...levels) <= 1, "within its dip");
wants.reduced = true;
assert.deepEqual([...new Set(run())], [1], "steady for whoever wants no movement");
page.shown = false;
run();
assert.equal(due.length, 0, "it ends with its picture");
