// What has run out by itself is asked for from a page that is in sight alone: an open counts as the player's visit (SC79).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { fakeDocument } from "../../fake-dom";
import { page, payload, wait } from "../page";

const { view } = payload<Wire["Shown"]>("first_day");
assert.ok(view.coming);
const TICK_MS = 5000, later = globalThis.setTimeout, clock = Date.now.bind(Date), steady = performance.now.bind(performance);
let ticks: (() => void)[] = [], gone = 0, opens = 0;
Date.now = () => clock() + gone;
performance.now = () => steady() + gone;
globalThis.setTimeout = ((f: () => void, ms?: number) => (ms === TICK_MS ? (ticks.push(f), 0) : later(f, ms))) as typeof setTimeout;
await page(["first_day"], (server) => {
  const open = server.open.bind(server);
  server.open = (...sent) => { opens += 1; return open(...sent); };
});
const tick = async (): Promise<number> => {
  const due = ticks, before = opens;
  ticks = [];
  for (const f of due) f();
  await wait(5);
  return opens - before;
};

assert.equal(await tick(), 0, "nothing has run out yet");
gone = (view.coming.at - view.at + 1) * 1000;
Object.assign(fakeDocument, { visibilityState: "hidden" });
assert.equal(await tick(), 0, "a hidden page opened the town");
Object.assign(fakeDocument, { visibilityState: "visible" });
assert.equal(await tick(), 1, "a page in sight didn't ask");
