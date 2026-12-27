// A note that nothing but a job that can be tapped has room for waits, its thing unlit (921, SC53). One that waited through a whole
// visit comes on the next, over as few of them as it can, and still keeps off what it may never cover. A visit ends with the tab, or
// after an hour away: a reload is the same one.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { over, type Box } from "../../../src/reset/talk/place";
import { FakeEvent, fakeDocument } from "../../fake-dom";
import { noteBox, page, payload, pressed, set, upNote, type Page } from "../page";

const quiet = payload<Wire["Shown"]>("quiet");
const view: Wire["View"] = { ...quiet.view, questions: [], notes: [{ line: "a", text: "About a.", beside: { to: "part", id: "mix" }, links: [], leads: null }] };
const stored = (): Storage => {
  const kept = new Map<string, string>();
  return { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => { kept.set(k, v); }, removeItem: (k: string) => { kept.delete(k); } } as Storage;
};
const real = Date.now;
let clock = 0, away = 0;
Date.now = () => real() + away;

const GOAL: Box = { left: 0, top: 345, width: 360, height: 60 };
/** The jobs fill the screen: each takes a tap, or none does. */
function jobs(p: Page, ready: boolean): void {
  for (const tile of p.root.querySelectorAll(".work-card")) {
    for (const name of ["ready", "unready", "running", "goal"]) tile.classList.remove(name);
    tile.classList.add(ready ? "ready" : "unready");
  }
  p.root.querySelectorAll(".work-card > .card-tap").forEach((tap, i) => {
    const top = i % 2 ? 345 : 0, height = i % 2 ? 395 : 295;
    tap.rect = { left: 0, top, width: 360, height, right: 360, bottom: top + height };
  });
}

/** A phone's page with the note's thing at 300, in this tab's session and this browser's store. */
async function open(tab: Storage, browser: Storage): Promise<Page> {
  const p = await page(["quiet"], (s) => {
    Object.assign(globalThis, { sessionStorage: tab });
    Object.assign(window, { localStorage: browser, innerHeight: 740 });
    s.open = () => Promise.resolve({ ...quiet, view });
  }, () => (clock += 10_000));
  set(p, ".th", 10, 300, 200, 40);
  set(p, ".goal-bar", GOAL.left, GOAL.top, GOAL.width, GOAL.height);
  jobs(p, true);
  noteBox().rect = { left: 0, top: 0, width: 240, height: 60, right: 240, bottom: 60 };
  await pressed();
  return p;
}
const waits = (p: Page, when: string): void => {
  assert.equal(upNote(), null, when);
  assert.equal(p.root.querySelectorAll(".noted").length, 0, `${when}: its thing glows`);
};

// it comes at the scroll that leaves it a tile that can't be tapped
let p = await open(stored(), stored());
waits(p, "it lies on a job that can be tapped");
jobs(p, false);
fakeDocument.body.dispatchEvent(new FakeEvent("scroll"));
await new Promise((done) => setTimeout(done, 200));
assert.equal(upNote(), "a", "a scroll left room");

// one that was up in a visit hasn't waited it through, though its room went
const seen = stored();
const same = stored();
p = await open(same, seen);
jobs(p, false);
await pressed();
jobs(p, true);
await pressed();
waits(p, "its room has gone");
p = await open(same, seen);
waits(p, "a reload after it was up");
p = await open(stored(), seen);
waits(p, "it was up in the last visit");

const tab = stored(), browser = stored();
p = await open(tab, browser);
waits(p, "the first visit");
away += 30 * 60_000;
p = await open(tab, browser);
waits(p, "a reload is no new visit");

for (const [when, next] of [["an hour away", tab], ["a new tab", stored()]] as const) {
  if (when === "an hour away") away += 60 * 60_000;
  p = await open(next, browser);
  assert.equal(upNote(), "a", `it waited a visit: ${when}`);
  assert.equal(p.root.querySelectorAll(".noted").length, 1, `${when}: its thing has no light`);
  const at = { left: parseFloat(noteBox().style["left"]!), top: parseFloat(noteBox().style["top"]!), width: 240, height: 60 };
  assert.ok(!over(at, GOAL), `${when}: the note lies on the goal line: ${JSON.stringify(at)}`);
}
Date.now = real;
