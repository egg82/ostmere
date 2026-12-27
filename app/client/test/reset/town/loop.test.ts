// What moves in a picture: the frames build.py writes (<file>_1 to <file>_8), and <file>_still for whoever wants no movement.
import assert from "node:assert/strict";
import { filesOf, frameAt, Loops } from "../../../src/reset/scene/loop";

const loop = { frames: 3, ms: 100 };
assert.deepEqual(filesOf({ state: "smoke", loop }, false), ["smoke_1", "smoke_2", "smoke_3"], "each frame in turn");
assert.deepEqual(filesOf({ state: "smoke", loop }, true), ["smoke_still"], "one drawing under reduced motion");
assert.deepEqual(filesOf({ state: "full", loop: null }, false), ["full"], "a still thing is its one file");
assert.deepEqual(filesOf({ state: null, loop: null }, false), [], "nothing says which: nothing is asked for");
assert.deepEqual([0, 99, 100, 299, 300].map((now) => frameAt(loop, now)), [0, 0, 1, 2, 0], "the last frame runs into the first");

const page = { shown: true }, frames = [0, 1].map(() => ({ style: { visibility: "" }, get isConnected() { return page.shown; } }));
let due: (() => void)[] = [];
Object.assign(globalThis, { window: { setTimeout: (fn: () => void) => due.push(fn), clearTimeout: () => { due = []; } } });
let clock = 0;
Object.defineProperty(performance, "now", { value: () => clock });
const pass = (): void => { clock += 200; const now = due; due = []; now.forEach((fn) => { fn(); }); };
new Loops().show([{ loop: { frames: 2, ms: 160 }, frames }]);
assert.equal(frames.filter((f) => f.style.visibility === "").length, 1, "one frame shows at a time");
pass();
assert.equal(due.length, 1, "it goes on while its picture is on the page");
page.shown = false;
pass();
assert.equal(due.length, 0, "and ends with it");
