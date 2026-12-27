// The one box of the lessons (SC53): which is up, where it goes, and what it never lies over (664).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { RAIL, UPRIGHT } from "../../../src/ui/layout";
import { over, placeBy, pointAt, type Box } from "../../../src/reset/talk/place";
import { FakeEl, FakeEvent, fakeDocument } from "../../fake-dom";
import { noteBox, openMore, page, payload, pressed, set, upNote, wait, type Page } from "../page";

// Beside its thing, over the fewest things to tap; the sides in this order where they are alike: under, over, right, left
{
  const screen: Box = { left: 0, top: 0, width: 400, height: 400 }, thing: Box = { left: 150, top: 150, width: 100, height: 100 };
  const size = { width: 100, height: 50 };
  const under = { left: 0, top: 250, width: 400, height: 150 }, above = { left: 0, top: 0, width: 400, height: 150 };
  const right = { left: 250, top: 150, width: 150, height: 100 }, left = { left: 0, top: 150, width: 150, height: 100 };
  const at = (taps: Box[], never: Box[] = []): unknown => { const got = placeBy(thing, size, { screen, never, taps }); return got && [got.spot.left, got.spot.top, got.spot.side, got.cost]; };
  assert.deepEqual(at([]), [150, 260, "under", 0]);
  assert.deepEqual(at([under]), [150, 90, "over", 0]);
  assert.deepEqual(at([under, above]), [260, 150, "right", 0]);
  assert.deepEqual(at([under, above, right]), [40, 150, "left", 0]);
  assert.deepEqual(at([under, under, above, right, right, left, left]), [150, 90, "over", 1], "not the side with the fewest");
  assert.equal(at([], [under, above, right, left]), null, "it lies over what it never may");
  // a bar right under the thing: past it, not on it
  const bar = { left: 0, top: 250, width: 400, height: 30 };
  assert.deepEqual(at([], [bar, above, right, left]), [150, 290, "under", 1]);
  assert.deepEqual(at([right], [bar, above, left]), [260, 150, "right", 1], "it stands past a bar with room beside its thing");
}

// A phone's page that is full: a pinned strip, cards from edge to edge, the bar over the tabs and the tabs. Wherever its thing is, the
// note is there, whole, and over none of what it may not cover.
{
  const screen: Box = { left: 0, top: 0, width: 360, height: 684 };
  const never = [{ left: 0, top: 0, width: 360, height: 80 }, { left: 0, top: 632, width: 360, height: 52 }, { left: 0, top: 684, width: 360, height: 56 }];
  const taps = Array.from({ length: 6 }, (_, i) => ({ left: 8, top: 84 + i * 91, width: 344, height: 88 }));
  for (const size of [{ width: 320, height: 60 }, { width: 320, height: 170 }]) {
    for (const thing of [...taps, never[1]!, { left: 0, top: 684, width: 72, height: 56 }]) {
      const got = placeBy(thing, size, { screen, never: never.filter((n) => n !== thing), taps });
      assert.ok(got, `no place by ${JSON.stringify(thing)}`);
      const box = { ...got.spot, ...size };
      assert.ok(![thing, ...never].some((n) => over(box, n)) && box.top >= 0 && box.top + box.height <= 632, JSON.stringify({ thing, box }));
      const tip = got.spot.left + pointAt(got.spot, size, thing);
      assert.ok(tip >= thing.left && tip <= thing.left + thing.width, "it points beside its thing");
    }
  }
}

type Shown = Wire["Shown"];
const quiet = payload<Shown>("quiet");
const card = quiet.view.cards[0]!.card;
const CARD = `[data-card="${card}"]`;
const note = (line: string, to: "card" | "part" | "store" | "skill", id: string, text = `About ${line}.`): Wire["Note"] => ({ line, text, beside: { to, id }, links: [], leads: null });

let view = {} as Wire["View"];
let clock = 0;
async function open(notes: Wire["Note"][], change: Partial<Wire["View"]> = {}, phone = false, wide = false): Promise<Page> {
  view = { ...structuredClone(quiet.view), notes, questions: [], ...change };
  return page(["quiet"], (s) => {
    s.open = () => Promise.resolve({ ...structuredClone(quiet), view });
    if (phone || wide) Object.assign(window, { matchMedia: (q: string) => ({ matches: q === (wide ? RAIL : UPRIGHT), addEventListener: () => undefined }) });
  }, () => (clock += 10_000));
}
/** The next view from the server, which is no press of the player's. */
const next = (p: Page, change: Partial<Wire["View"]> = {}): void => {
  view = { ...view, ...change, actions: view.actions + 1 };
  p.held.take({ kind: "view", view });
};
const ringed = (): FakeEl[] => fakeDocument.body.querySelectorAll(".noted");
const one = (p: Page, sel: string): FakeEl => { const n = p.root.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };

// two due at once: one is up, the other when the first is dismissed; said to a screen reader once, when it comes
let p = await open([note("a", "card", card), note("b", "part", "mix")]);
set(p, CARD);
set(p, ".th", 10, 300);
await pressed();
assert.equal(upNote(), "a");
assert.equal(fakeDocument.body.querySelectorAll(".note").length, 1);
assert.deepEqual(ringed(), [one(p, CARD)]);
const said = fakeDocument.body.querySelector(".note-said")!;
assert.equal(said.textContent, "About a.");
said.textContent = "";
await pressed();
assert.equal(said.textContent, "", "said again");
noteBox().querySelector(".cross")!.click();
await wait(30);
assert.equal(upNote(), "b");
assert.deepEqual(ringed(), [one(p, ".th")]);
assert.equal(said.textContent, "About b.");

// the thing gone: the box and the ring go with it, and nothing is told as dismissed
p = await open([note("a", "card", card)]);
set(p, CARD);
await pressed();
assert.equal(upNote(), "a");
const was = one(p, CARD);
next(p, { cards: view.cards.slice(1) });
await wait(20);
assert.equal(upNote(), null);
assert.ok(!was.classList.contains("noted"));
assert.deepEqual(p.server.looked.filter((id) => id === "a"), []);

// a question that waits takes the ring, not the box
p = await open([note("a", "card", card)], { questions: payload<Shown>("talk/hard").view.questions });
set(p, CARD);
await pressed();
assert.equal(upNote(), "a");
assert.deepEqual(ringed(), []);

// the box goes with its thing, once a frame, and looks for another gap when it would cover something
p = await open([note("a", "card", card)]);
set(p, CARD, 10, 300);
await pressed();
assert.equal(noteBox().style["top"], "350px");
let frames = 0;
const frame = window.requestAnimationFrame;
window.requestAnimationFrame = (f) => { frames++; return frame(f); };
set(p, CARD, 10, 250);
for (let n = 0; n < 5; n++) fakeDocument.body.dispatchEvent(new FakeEvent("scroll"));
await wait(20);
assert.equal(frames, 1, "the page was measured more than once in a frame");
assert.equal(noteBox().style["top"], "300px");
assert.equal(noteBox().dataset["side"], "under");
// it goes on over things to tap, but over no strip, tabs or bar over them: there it changes sides
set(p, '.tab[data-tab="town"]', 0, 260, 360, 44);
fakeDocument.body.dispatchEvent(new FakeEvent("scroll"));
await wait(200);
assert.equal(noteBox().style["top"], "300px", "it jumped off a thing to tap");
for (const bar of [".tabs", ".strip"]) {
  set(p, bar, 0, 290, 360, 450);
  fakeDocument.body.dispatchEvent(new FakeEvent("scroll"));
  await wait(20);
  assert.deepEqual([noteBox().dataset["side"], noteBox().style["top"]], ["over", "180px"], `it lies over ${bar}`);
  set(p, bar, 0, 0, 0, 0);
  set(p, CARD, 10, 20);   // no room over it: back under
  fakeDocument.body.dispatchEvent(new FakeEvent("scroll"));
  await wait(20);
  assert.equal(noteBox().dataset["side"], "under");
  set(p, CARD, 10, 250);
  fakeDocument.body.dispatchEvent(new FakeEvent("scroll"));
  await wait(20);
}

// a sheet is modal and over everything: no note is up while one is, and it is back when the sheet closes
p = await open([note("a", "card", card)]);
set(p, CARD);
await pressed();
const sheet = document.createElement("dialog");
document.body.append(sheet);
sheet.showModal();
await pressed();
assert.equal(upNote(), null, "a note lies behind the sheet");
sheet.close();
await wait(20);
assert.equal(upNote(), "a", "the sheet closed with no press, and the note didn't come back");

// the settings are a sheet too, though no dialog: no note lies on them, and it is back when they are shut by a key
openMore(p.root);
await pressed();
assert.equal(upNote(), null, "a note lies on the settings");
fakeDocument.body.querySelector(".sm-sheet")!.dispatchEvent(Object.assign(new FakeEvent("keydown"), { key: "Escape" }));
await wait(20);
assert.equal(upNote(), "a", "the settings shut with no press, and the note didn't come back");

// nor under a scene, which has the page to itself
const scene = document.createElement("div");
scene.className = "scene-screen";
document.body.append(scene);
await pressed();
assert.equal(upNote(), null, "a note lies on a scene");
scene.remove();
await pressed();
assert.equal(upNote(), "a");

// the light on its thing is outside the edge and never a line, which means picked; it holds still where motion is unwanted
{
  const css = readFileSync("src/reset/css/talk.css", "utf8"), light = css.split("\n").filter((l) => /^(@media[^{]*\{ )?\.noted|^@keyframes noted/.test(l)).join("\n");
  assert.ok(/box-shadow: 0 0 /.test(light) && !/outline|border|inset/.test(light), light);
  assert.ok(/:where\(\[data-motion="off"\]\) \.noted \{ animation: none;/.test(css));
}

// a phone's hands row and pinned strip lie over what scrolls under them: a thing wholly under one isn't in sight, and doesn't hold
// back the next note. The row's own thing is in sight where it is.
for (const bar of [".th-foot", ".strip"]) {
  p = await open([note("a", "card", card), note("b", "part", "mix")], { top_line: { line: "x1", voice: "telling", person: null, name: null, face: null, text: "A line.", links: [], leads: null, struck: false, tap: null }, opened: { open_parts: ["mix", "book"], open_skills: [] } }, true);
  Object.assign(globalThis, { getComputedStyle: (n: FakeEl) => ({ bottom: "0px", position: n.matches(".strip") ? "sticky" : n.matches(".th-foot") ? "fixed" : "static" }) });
  set(p, ".strip", 0, 0, 360, 80);
  set(p, ".th-foot", 0, 640, 360, 48);
  set(p, ".th", 0, 640, 240, 48);
  set(p, CARD, 0, bar === ".strip" ? 20 : 645, 360, 40);
  await pressed();
  assert.equal(upNote(), "b", `a note stands by a card under ${bar}`);
  set(p, CARD, 0, 300, 360, 40);
}

const scrolls = async (): Promise<void> => { fakeDocument.body.dispatchEvent(new FakeEvent("scroll")); await wait(200); };
const top = (): number => parseFloat(noteBox().style["top"]!);

// past an edge of the screen: at that edge, pointing there, and a tap on the note scrolls to its thing without using it up
p = await open([note("a", "card", card)]);
set(p, CARD, 10, 300);
await pressed();
let brought = 0;
Object.assign(one(p, CARD), { scrollIntoView: () => { brought++; } });
noteBox().click();
assert.equal(brought, 0, "a tap on a note by its thing scrolled");
for (const [at, side] of [[5000, "over"], [-900, "under"]] as const) {
  set(p, CARD, 10, at);
  await scrolls();
  assert.deepEqual([upNote(), noteBox().dataset["side"]], ["a", side]);
  assert.ok(side === "under" ? top() < 60 : top() + 60 > window.innerHeight - 60 && top() + 60 <= window.innerHeight, `${top()}`);
}
noteBox().click();
assert.equal(brought, 1, "a tap on the note doesn't lead to its thing");
const words = noteBox().querySelector(".note-words")!;
assert.deepEqual([words.getAttribute("role"), words.getAttribute("tabindex")], ["button", "0"]);
words.dispatchEvent(Object.assign(new FakeEvent("keydown"), { key: "Enter" }));
assert.equal(brought, 2, "the keyboard has no way to it");
assert.ok(!p.server.looked.includes("a"));
set(p, CARD, 10, 300);
await scrolls();
assert.deepEqual([upNote(), noteBox().style["top"], words.getAttribute("role")], ["a", "350px", null]);

// on another tab: by that tab's mark, which has the light. A note whose thing is in sight goes before it. Opening the tab doesn't use it
// up: it then stands by its thing
p = await open([note("k", "skill", "k1")]);
const town = '.tab[data-tab="town"]';
set(p, town, 72, 690, 72, 50);
await pressed();
assert.deepEqual([upNote(), noteBox().dataset["side"]], ["k", "over"]);
assert.deepEqual(ringed(), [one(p, town)]);
next(p, { notes: [note("k", "skill", "k1"), note("a", "card", card)] });
set(p, CARD, 10, 300);
await pressed();
assert.equal(upNote(), "a", "one on another tab held back one in sight");
noteBox().querySelector(".cross")!.click();
await wait(30);
assert.equal(upNote(), "k");
one(p, town).click();
set(p, '.skill-row[data-skill="k1"]', 10, 200);
await wait(20);
assert.equal(upNote(), "k");
assert.deepEqual(ringed(), [one(p, '.skill-row[data-skill="k1"]')]);
assert.ok(!p.server.looked.includes("k"), "opening the tab used it up");

// the stores are on Town on a phone, over every page of one column, and on a tab of their own on a wide page
for (const [phone, wide] of [[true, false], [false, false], [false, true]] as const) {
  p = await open([note("s", "store", "s00")], { opened: { open_parts: ["ledger", "book"], open_skills: [] } }, phone, wide);
  for (const n of p.root.querySelectorAll(".store-row, .head-tiles")) n.rect = { left: 0, top: 0, width: 0, height: 0, right: 0, bottom: 0 };
  set(p, wide ? '.tab[data-tab="stores"]' : town, 72, 690, 72, 50);
  await pressed();
  assert.equal(upNote(), phone || wide ? "s" : null);
}

// no place for the first, with no strip on the page either: it waits, unlit, and the next waits behind it (921); it is neither told nor
// dismissed, and shows once there is room
p = await open([note("a", "card", card), note("b", "part", "mix")], { opened: { open_parts: ["mix", "book"], open_skills: [] } }, true);
Object.defineProperty(noteBox(), "offsetHeight", { configurable: true, get: () => (noteBox().textContent.includes("About a.") ? 500 : 60) });
noteBox().rect = { left: 0, top: 0, width: 240, height: 60, right: 240, bottom: 60 };
set(p, CARD, 0, 100, 360, 2000);
set(p, ".th", 10, 300);
await wait(5);
fakeDocument.body.dispatchEvent(new FakeEvent("click"));
await wait(5);
assert.equal(upNote(), null, "the next one passed the one that waits");
assert.deepEqual(ringed(), [], "the thing of a waiting note is lit");
assert.equal(fakeDocument.body.querySelector(".note-said")!.textContent, "");
set(p, CARD, 0, 650, 360, 40);
set(p, ".th", 10, 750);
fakeDocument.body.dispatchEvent(new FakeEvent("click"));
await wait(5);
assert.equal(upNote(), "a", "the waiting one didn't come once there was room");

// one that waits and then has its thing out of sight still holds the next back
p = await open([note("a", "card", card), note("b", "part", "mix")], { opened: { open_parts: ["mix", "book"], open_skills: [] } }, true);
Object.defineProperty(noteBox(), "offsetHeight", { configurable: true, get: () => (noteBox().textContent.includes("About a.") ? 500 : 60) });
noteBox().rect = { left: 0, top: 0, width: 240, height: 60, right: 240, bottom: 60 };
set(p, CARD, 0, 100, 360, 2000);
set(p, ".th", 10, 300);
await pressed();
for (const n of p.root.querySelectorAll(CARD)) n.rect = { left: 0, top: 0, width: 0, height: 0, right: 0, bottom: 0 };
await pressed();
assert.equal(upNote(), null, "the next one came while the first was out of sight");
