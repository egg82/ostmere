// The answer that brings the next scene is late, or never comes: no press is lost, and none leaves the scene (SC6, SC7).
import assert from "node:assert/strict";
import { RAIL } from "../../../src/ui/layout";
import { AGAIN, button, ground, ids, LAST, NEXT, run, scene, two, up } from "./runs";

// the next one is late: a press is kept until it comes, and more of them are the same one
for (const press of [ground, button]) {
  const r = await run(two, {}, {}, false);
  await press(r.p);
  for (let i = 0; i < 3; i++) await press(r.p);
  assert.deepEqual([ids(r.p), r.p.main().textContent, r.p.main().getAttribute("aria-busy"), r.asked], [["s1", "s2"], NEXT, "true", ["s"]]);
  await r.answer();
  assert.deepEqual([ids(r.p), r.p.main().getAttribute("aria-busy")], [["s1", "s2", "t1"], null]);
}

// no answer to either try: a press asks again and says so, still on the scene, and once there is one the run goes on
let r = await run(two, {}, {}, false);
await button(r.p);
for (let i = 0; i < 2; i++) await r.answer(new Error("cut off"));
assert.equal(r.p.main().textContent, NEXT, "nobody has pressed yet");
await ground(r.p);
for (let i = 0; i < 2; i++) await r.answer(new Error("cut off"));
assert.deepEqual([ids(r.p), r.p.main().textContent, r.asked.length], [["s1", "s2"], AGAIN, 4]);
r.own.now = true;
await ground(r.p);
assert.deepEqual([ids(r.p), r.p.main().textContent], [["s1", "s2", "t1"], NEXT]);

// the same at the very end: the ground neither asks nor leaves
r = await run([two[0]!], {}, {}, false);
await button(r.p);
assert.equal(r.p.main().textContent, LAST);
await ground(r.p);
for (let i = 0; i < 2; i++) await r.answer(new Error("cut off"));
await ground(r.p);
assert.deepEqual([up(r.p), r.asked.length], [true, 2]);

// it said that this was all, and a scene came with the answer: it says so before it goes on
r = await run([two[0]!], {}, { scene: scene("late", ["l1", "l2"]) }, false);
await button(r.p);
assert.equal(await button(r.p), LAST);
await r.answer();
assert.deepEqual([ids(r.p), r.p.main().textContent], [["s1", "s2"], NEXT]);
await button(r.p);
assert.deepEqual(ids(r.p), ["s1", "s2", "l1"]);

// what comes is said in the strip: a tap that waited for it doesn't leave
r = await run([scene("s", ["s1", "s2", "s3"]), scene("t", ["t1"], { picture: null })], {}, {}, false, RAIL);
for (let i = 0; i < 3; i++) await ground(r.p);
assert.equal(r.p.main().getAttribute("aria-busy"), "true");
await r.answer();
assert.deepEqual([up(r.p), r.p.main().textContent, r.p.main().getAttribute("aria-busy")], [true, LAST, null]);
