// Where no strip is (talk-strip.test.ts has the strip), a line of talk is reported as shown once it has been in the player's view, and for as long as the server says it is owed: not for
// being in the page, not from a hidden tab, and not remembered by the tab past the server's next answer.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { inView } from "../../../src/reset/talk/sight";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { page, payload, wait, watching, type Page } from "../page";

type View = Wire["View"];
const base = payload<Wire["Shown"]>("talk/hard").view;
const all = base.talk.map((l) => l.line);
/** As the server answers: every line a new object, owed or not. */
const answered = (owed: boolean): View => ({ ...base, talk: base.talk.map((l) => ({ ...l, reply: true, unheard: owed })) });

const told: string[][] = [];
let answer = (): Promise<void> => Promise.resolve();
const up = async (v: View = answered(true)): Promise<Page> => {
  told.length = 0;
  watching.length = 0;
  answer = () => Promise.resolve();
  return page(["talk/hard"], (s) => {
    s.open = async () => ({ kind: "view", view: v });
    s.look = (r) => { if (r.talk_ids.length > 0) told.push([...r.talk_ids]); return answer(); };
  });
};
const onLines = (): { sees(t: FakeEl): void; node: FakeEl }[] =>
  watching.flatMap((w) => [...w.on].filter((n) => n.className.includes("said")).map((node) => ({ sees: w.sees, node })));
/** The lines at these places come into view. */
const see = async (...at: number[]): Promise<void> => {
  const on = onLines();
  for (const i of at.length > 0 ? at : on.keys()) on[i]?.sees(on[i]!.node);
  await wait(20);
};
const again = async (p: Page, v: View): Promise<void> => { p.held.take({ kind: "view", view: v }); await wait(80); };
const visibility = (state: "hidden" | "visible"): void => {
  Object.assign(fakeDocument, { visibilityState: state });
  fakeDocument.fire({ type: "visibilitychange" } as never, false);
};

// all of it, or the end of one that is taller than the screen
const at = (top: number, height: number, room = 600): boolean => {
  const shown = Math.max(0, Math.min(top + height, room) - Math.max(top, 0));
  return inView({ isIntersecting: shown > 0, intersectionRatio: shown / height, boundingClientRect: { height, bottom: top + height } as DOMRect, rootBounds: { height: room, bottom: room } as DOMRect });
};
assert.deepEqual([at(500, 100), at(550, 100), at(-50, 100), at(700, 100)], [true, false, false, false]);
assert.deepEqual([at(0, 900), at(-200, 900), at(-300, 900), at(-400, 900), at(-950, 900)], [false, false, true, true, false], "a line taller than the screen counts with its end");

// in the page is not in view; each line is told as it comes into view
let p = await up();
assert.equal(onLines().length, all.length, "each owed line is watched");
assert.deepEqual(told, [], "reported for being in the page");
await see(0);
assert.deepEqual(told, [[all[0]]]);
assert.equal(onLines().length, all.length - 1);
await see();
assert.deepEqual(told.flat(), all);

// a line said twice running: the next answer says it is owed again, and it is told again
await again(p, answered(true));
await see();
assert.deepEqual(told.flat(), [...all, ...all]);

// what the server no longer owes isn't watched
p = await up(answered(false));
assert.equal(onLines().length, 0);

// the same answer drawn again watches each line once, and tells none twice
const v = answered(true);
p = await up(v);
await again(p, { ...v });
assert.equal(onLines().length, all.length, "an observer of an earlier draw stayed behind");
await see(0);
await again(p, { ...v });
await see();
assert.deepEqual(told.flat(), all);

// one that didn't arrive is told again when it is next in view
const lost = answered(true);
p = await up(lost);
answer = () => Promise.reject(new Error("no answer"));
await see(0);
answer = () => Promise.resolve();
await again(p, { ...lost });
await see(0);
assert.deepEqual(told, [[all[0]], [all[0]]]);

// not while the tab is hidden, and once it is seen
p = await up();
visibility("hidden");
await see();
assert.deepEqual(told, [], "reported from a hidden tab");
visibility("visible");
await see();
assert.deepEqual(told.flat(), all);

// under a scene no line is in the page to be seen
p = await up();
await again(p, { ...answered(true), scene: payload<Wire["Shown"]>("scene_day").view.scene! });
assert.ok(p.root.querySelector(".scene-screen"), "the scene isn't up");
assert.deepEqual(onLines().filter((w) => w.node.isConnected), []);
