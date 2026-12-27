// What a lesson's box may cover (919, SC53): empty ground first, then a group's heading, then a tile that can't be tapped now, and as few
// of those as may be. Where none of these has room it waits; one that has waited a visit (921) comes over as few things that can be tapped. The goal line and the mix bar at the head are never covered, like the strip and the tabs.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { over, placeBy, type Box } from "../../../src/reset/talk/place";
import { noteBox, page, payload, pressed, set, upNote, type Page } from "../page";

{
  const screen: Box = { left: 0, top: 0, width: 400, height: 400 }, thing: Box = { left: 150, top: 150, width: 100, height: 100 };
  const size = { width: 100, height: 50 };
  const under = { left: 0, top: 250, width: 400, height: 150 }, above = { left: 0, top: 0, width: 400, height: 150 };
  const right = { left: 250, top: 150, width: 150, height: 100 }, left = { left: 0, top: 150, width: 150, height: 100 };
  const at = (taps: Box[], headings: Box[]): unknown => placeBy(thing, size, { screen, never: [], taps, headings })?.spot.side;
  assert.equal(at([], [under]), "over", "empty ground before a heading");
  assert.equal(at([under], [above]), "right", "empty ground before a heading and a tile");
  assert.equal(at([under, right, left], [above]), "over", "a heading before a tile");
  assert.equal(at([under, above, right, left], [under]), "over", "of tiles alike, the one with no heading besides");
  const ready = (taps: Box[], never: Box[] = [], waited = true): unknown => placeBy(thing, size, { screen, never, taps, ready: taps }, undefined, waited)?.spot.side;
  assert.equal(ready([under, under, above, right, right, left, left], [], false), undefined, "no side is clear: it waits");
  assert.equal(ready([under, above, right]), "left", "a clear side before anything that can be tapped");
  assert.equal(ready([under, under, above, right, right, left, left]), "over", "it has waited a visit: over the fewest");
  assert.equal(ready([under], [above, right, left]), "under", "and never over what it may not, whatever that costs");
  assert.equal(ready([], [under, above, right, left]), undefined);
  // large text: too tall for either side of a slot of no height, which is nothing to keep off: it stands where the bars leave room
  const slot: Box = { left: 0, top: 250, width: 400, height: 0 }, strip: Box = { left: 0, top: 0, width: 400, height: 100 };
  const got = placeBy(slot, { width: 100, height: 200 }, { screen, never: [strip], taps: [] });
  assert.ok(got && got.spot.top >= 100 && got.spot.top + 200 <= 400, JSON.stringify(got));
}

const quiet = payload<Wire["Shown"]>("quiet");
const card = quiet.view.cards[0]!.card;
const CARD = `[data-card="${card}"]`;
const view: Wire["View"] = { ...quiet.view, questions: [], notes: [{ line: "a", text: "About a.", beside: { to: "card", id: card }, links: [], leads: null }] };
let clock = 0;

/** A phone's page with the thing at 300 to 340, and `sel` right under it. */
async function beside(sel: string): Promise<Box> {
  const p: Page = await page(["quiet"], (s) => { s.open = () => Promise.resolve({ ...quiet, view }); }, () => (clock += 10_000));
  Object.assign(document.documentElement, { clientWidth: 360 });
  Object.assign(window, { innerHeight: 740 });
  set(p, CARD, 8, 300, 344, 40);
  set(p, sel, 0, 345, 360, 120);
  await pressed();
  assert.equal(upNote(), "a", sel);
  const style = noteBox().style;
  return { left: parseFloat(style["left"]!), top: parseFloat(style["top"]!), width: 240, height: 60 };
}

for (const sel of [".goal-bar", ".th-split"]) {
  const box = await beside(sel);
  assert.ok(!over(box, { left: 0, top: 345, width: 360, height: 120 }), `the note lies on ${sel}: ${JSON.stringify(box)}`);
}
