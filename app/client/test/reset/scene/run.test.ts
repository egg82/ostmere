// The scenes of a visit are one run: the press after a scene's last line brings the next one's first, and only the button leaves
// (SC5 to SC8, SC14).
import assert from "node:assert/strict";
import { RAIL } from "../../../src/ui/layout";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { wait } from "../page";
import { button, ending, gift, ground, homely, ids, LAST, line, NEXT, parts, run, scene, taps, thing, two, up, view } from "./runs";

// four presses for two scenes of two lines: three bring a line, the last leaves, and each scene is told of at its own last line
let { p, asked } = await run(two);
const light = (): string | undefined => p.root.querySelector(".scene-screen .picture")!.dataset["light"];
const main = p.main(), log = p.root.querySelector(".saying")!, first = p.lines()[0]!;
assert.deepEqual([await button(p), ids(p), asked], [NEXT, ["s1", "s2"], ["s"]]);
assert.equal(light(), taps.picture!.light);
const moved = (): (FakeEl | null)[] => p.root.querySelectorAll(".moved").map((m) => m.parentNode);
assert.deepEqual(moved(), [p.lines()[1]!.parentNode], "what it moved comes with its last line");
assert.deepEqual([await button(p), ids(p), asked], [NEXT, ["s1", "s2", "t1"], ["s"]]);
assert.equal(light(), "night");
assert.deepEqual(parts(p), [["s1", "s2"], ["t1"]]);
assert.equal(p.lines()[0], first, "the lines before are made again, and read out again");
assert.equal(p.root.querySelector(".saying"), log);
assert.deepEqual(moved(), [p.lines()[1]!.parentNode], "it is said once, under its own scene");
assert.equal(p.rest().disabled, false);
assert.deepEqual([fakeDocument.activeElement, p.main()], [main, main]);
assert.deepEqual([await button(p), ids(p).length, asked, up(p)], [NEXT, 4, ["s", "t"], true]);
assert.deepEqual([await button(p), up(p)], [LAST, false]);

// by the ground too, but never out: at the end a tap there does nothing at all
({ p, asked } = await run(two));
for (let i = 0; i < 3; i++) {
  p.root.querySelector(".saying")!.focus();   // as a browser does when it is tapped
  await ground(p);
  assert.equal(fakeDocument.activeElement, p.main(), "the keyboard was left on the box");
}
assert.deepEqual([ids(p), p.main().textContent], [["s1", "s2", "t1", "t2"], LAST]);
const shape = (): string => p.root.querySelectorAll(".scene-screen, .scene-screen *").map((n) => n.className).join("|");
const before = shape();
for (let i = 0; i < 3; i++) await ground(p);
assert.deepEqual([up(p), shape(), asked], [true, before, ["s", "t"]]);
await button(p);
assert.equal(up(p), false);

// "Show the rest" is of the scene that is on
({ p } = await run(two));
p.rest().click();
await wait(5);
assert.deepEqual([ids(p), p.rest().disabled], [["s1", "s2"], true]);
await ground(p);
p.rest().click();
assert.equal(ids(p).length, 4);

// closed in the third: two are seen
({ p, asked } = await run([...two, scene("u", ["u1", "u2"])]));
for (let i = 0; i < 4; i++) await ground(p);
assert.deepEqual([ids(p).at(-1), asked], ["u1", ["s", "t"]]);

// the coming home is the first of the run, and alone it is all of it
({ p } = await run(two, { home: homely.home }));
const homes = homely.home.map((l) => l.line);
assert.deepEqual([ids(p), p.main().textContent], [homes, NEXT]);
await ground(p);
assert.deepEqual(parts(p), [homes, ["s1"]]);
({ p } = await run([], { home: homely.home }));
assert.equal(p.main().textContent, LAST);
await ground(p);
assert.ok(up(p), "the ground left the coming home");
await button(p);
assert.equal(up(p), false);

// a line that waits holds at a scene's end too; its thing brings the next scene, and never leaves the last
({ p } = await run([scene("s", ["s1", line("s2", { tap: thing })], { moved: [gift] }), scene("t", ["t1", line("t2", { tap: thing })])]));
for (let i = 0; i < 3; i++) await ground(p);
assert.deepEqual([ids(p), p.main().textContent, p.root.querySelectorAll(".moved").length], [["s1", "s2"], thing.name, 1]);
p.root.querySelector(".tap-mark")!.click();
await wait(5);
assert.deepEqual([ids(p), p.root.querySelector(".tap-mark")!.hidden], [["s1", "s2", "t1"], true]);
await ground(p);
assert.deepEqual([await button(p), up(p), p.main().textContent], [thing.name, true, LAST]);
await button(p);
assert.equal(up(p), false);

// the screen at the end of them is still to come, and its button is its own
({ p } = await run([two[0]!], {}, { end: ending }));
await ground(p);
assert.equal(p.main().textContent, NEXT);
await ground(p);
assert.ok(p.root.querySelector(".end-screen"));
assert.equal(p.main().textContent, ending.button);

// the next visit's scenes are a run of their own
({ p } = await run([two[0]!]));
for (let i = 0; i < 2; i++) await button(p);
assert.equal(up(p), false);
p.held.take({ kind: "view", view: view({ scene: two[1]! }) });
await wait(80);
assert.deepEqual(parts(p), [["t1"]]);
// with a place's page open under them it is the same screen that comes back
({ p } = await run([], { home: homely.home, places: homely.places }));
p.root.querySelectorAll(".way").find((w) => w.textContent === "the mill")!.click();
await wait(5);
assert.ok(p.root.querySelector(".visit-page"));
for (const [i, id] of ["v", "w"].entries()) {
  p.held.take({ kind: "view", view: view({ scene: scene(id, [id, `${id}2`]), places: homely.places }) });
  await wait(80);
  assert.deepEqual(parts(p), [[id]]);
  if (i === 0) for (let n = 0; n < 2; n++) await button(p);
}

// a short one stays in the strip, after the run: the scene before it is the last, and the ground doesn't leave it
({ p, asked } = await run([scene("s", ["s1", "s2", "s3"]), scene("t", ["t1"], { picture: null })], {}, {}, true, RAIL));
for (let i = 0; i < 4; i++) await ground(p);
assert.deepEqual([ids(p).filter((id) => id.startsWith("s")), up(p), p.main().textContent, asked], [["s1", "s2", "s3"], true, LAST, ["s"]]);
await button(p);
assert.equal(up(p), false);
assert.deepEqual([p.root.querySelectorAll(".strip .said").at(-1)!.dataset["line"], asked], ["t1", ["s", "t"]]);
