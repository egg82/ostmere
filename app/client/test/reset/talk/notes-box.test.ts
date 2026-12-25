// The one box of the lessons (SC53): which is up, where it goes, and how it lies over the strip where no gap holds it (591).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../src/api/reset";
import { keptOf } from "../../../src/reset/book/kept";
import { UPRIGHT } from "../../../src/ui/layout";
import { placeBy, type Box } from "../../../src/reset/talk/place";
import { FakeEl, FakeEvent, fakeDocument } from "../../fake-dom";
import { noteBox, page, payload, pressed, set, upNote, wait, type Page } from "../page";

// a side that has room, in this order: under, over, right, left; a gap anywhere else is none
{
  const screen: Box = { left: 0, top: 0, width: 400, height: 400 };
  const thing: Box = { left: 150, top: 150, width: 100, height: 100 };
  const size = { width: 100, height: 50 };
  const under = { left: 0, top: 250, width: 400, height: 150 }, above = { left: 0, top: 0, width: 400, height: 150 };
  const right = { left: 250, top: 150, width: 150, height: 100 }, left = { left: 0, top: 150, width: 150, height: 100 };
  assert.deepEqual(placeBy(thing, size, screen, []), { left: 150, top: 256 });
  assert.deepEqual(placeBy(thing, size, screen, [under]), { left: 150, top: 94 });
  assert.deepEqual(placeBy(thing, size, screen, [under, above]), { left: 256, top: 150 });
  assert.deepEqual(placeBy(thing, size, screen, [under, above, right]), { left: 44, top: 150 });
  const far = placeBy(thing, size, screen, [under, above, right, left, { left: 0, top: 150, width: 400, height: 100 }]);
  assert.equal(far, null);
  assert.equal(placeBy(thing, size, screen, [under, { left: 0, top: 50, width: 400, height: 100 }, right, left]), null, "it stands away from its thing");
}

type Shown = Wire["Shown"];
const quiet = payload<Shown>("quiet");
const card = quiet.view.cards[0]!.card;
const CARD = `[data-card="${card}"]`;
const note = (line: string, to: "card" | "part" | "store", id: string, text = `About ${line}.`): Wire["Note"] => ({ line, text, beside: { to, id }, links: [], leads: null });

let view = {} as Wire["View"];
let clock = 0;
async function open(notes: Wire["Note"][], change: Partial<Wire["View"]> = {}, phone = false): Promise<Page> {
  view = { ...structuredClone(quiet.view), notes, questions: [], ...change };
  return page(["quiet"], (s) => {
    s.open = () => Promise.resolve({ ...structuredClone(quiet), view });
    if (phone) Object.assign(window, { matchMedia: (q: string) => ({ matches: q === UPRIGHT, addEventListener: () => undefined }) });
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
assert.equal(noteBox().style["top"], "346px");
let frames = 0;
const frame = window.requestAnimationFrame;
window.requestAnimationFrame = (f) => { frames++; return frame(f); };
set(p, CARD, 10, 250);
for (let n = 0; n < 5; n++) fakeDocument.body.dispatchEvent(new FakeEvent("scroll"));
await wait(20);
assert.equal(frames, 1, "the page was measured more than once in a frame");
assert.equal(noteBox().style["top"], "296px");
set(p, '.tab[data-tab="town"]', 0, 240, 360, 44);
set(p, CARD, 10, 200);
fakeDocument.body.dispatchEvent(new FakeEvent("scroll"));
await wait(20);
assert.equal(noteBox().style["top"], "134px", "it lies over something to tap");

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

// the ring is inside its thing: outside it, the screen's edge and the next row take two sides of it
assert.ok(/^\.noted \{ outline: 2px solid var\(--ember-hot\); outline-offset: -2px; \}/m.test(readFileSync("src/reset/css/talk.css", "utf8")));
// but for a skill in the rail, whose words reach its edges: a ring inside it runs through them
assert.ok(/^\.rail \.skill-row\.noted \{ outline-offset: 2px; \}/m.test(readFileSync("src/reset/css/talk.css", "utf8")));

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

// Over the strip (591). The strip is at the top, the thing fills the rest: no gap.
const LONG = "Word ".repeat(40).trim();
Object.defineProperty(FakeEl.prototype, "scrollHeight", { configurable: true, get(this: FakeEl) { return this.textContent.length > 125 ? 100 : 40; } });
Object.defineProperty(FakeEl.prototype, "clientHeight", { configurable: true, get: () => 60 });
const line = (id: string, text: string): Wire["View"]["top_line"] => ({ line: id, voice: "telling", person: null, name: null, face: null, text, links: [], leads: null, struck: false, tap: null });
const full = async (text?: string, phone = false): Promise<Page> => {
  const made = await open([note("a", "card", card, text)], { top_line: line("x1", "The first line."), opened: { open_parts: ["mix", "book"], open_skills: [] } }, phone);
  set(made, ".strip", 0, 0, 360, 80);
  set(made, CARD, 0, 80, 360, 660);
  noteBox().rect = { left: 0, top: 0, width: 240, height: 60, right: 240, bottom: 60 };
  return made;
};
const strip = (): FakeEl => fakeDocument.body.querySelector(".strip")!;

// only at the player's first press after the newest line has been on screen
p = await full();
next(p);
await wait(20);
assert.equal(upNote(), null, "it came over the strip with no press");
await pressed();
assert.equal(upNote(), "a");
p = await full();
await pressed();
assert.equal(upNote(), null, "it came over a line that hadn't been on screen");
assert.deepEqual(ringed(), [one(p, CARD)], "the thing glows while the note waits");
await pressed();
assert.equal(upNote(), "a");

// the strip's size; its own tap is off while the note lies there, and a tap on a note that fits does nothing
assert.deepEqual([noteBox().style["left"], noteBox().style["top"], noteBox().style["width"], noteBox().style["height"]], ["0px", "0px", "360px", "80px"]);
assert.equal(strip().inert, true, "the strip can still be tapped");
noteBox().click();
assert.equal(upNote(), "a");
assert.deepEqual(p.server.looked.filter((id) => id === "a"), []);

// a new line takes the strip back at once, and the note returns in the same way
const passed = fakeDocument.body.querySelector(".note-passed")!;
assert.equal(passed.getAttribute("aria-live"), "polite");
assert.equal(passed.textContent, "");
// a finished job's words, which the strip itself announces (the scene's line above is read out by its own screen)
next(p, { ended: [{ card, name: "A job", result: null, lines: [{ ...line("x9", "A new line.")!, voice: "person", person: "p01", name: "Somebody" }], hurts: [], left_undone: false, replaced: false, at: 1, unheard: false }] });
// the strip was inert as the line came, which a screen reader doesn't hear: it is said to it
assert.equal(passed.textContent, "Somebody: A new line.");
assert.ok(strip().textContent.includes("A new line."));
assert.equal(upNote(), null, "a line was said under the note");
assert.equal(strip().inert, false);
await wait(20);
assert.equal(upNote(), null);
await pressed();
assert.equal(upNote(), "a");

// too long for three rows: cut at a whole word, and a tap then opens it on the Book's Notes and dismisses it
p = await full(LONG);
await pressed();
await pressed();
const cut = (): FakeEl => noteBox().querySelector(".note-words")!;
const words = cut().textContent;
assert.ok(words.endsWith("Word\u2026") && words.length <= 125, words);
// a keyboard reaches the tap: the words are a button, and Enter or Space on them opens as a tap does
assert.deepEqual([cut().getAttribute("role"), cut().getAttribute("tabindex")], ["button", "0"]);
const key = (on: FakeEl, k: string): boolean => on.dispatchEvent(Object.assign(new FakeEvent("keydown"), { key: k }));
key(cut(), "Tab");
key(noteBox().querySelector(".cross")!, "Enter");
assert.ok(!p.server.looked.includes("a"), "another key, or the cross's own, opened it");
// a redraw makes the button again: the keyboard stays on it (a browser drops it as the attribute goes, which here a test does)
cut().focus();
const drop = cut().removeAttribute.bind(cut());
cut().removeAttribute = (k: string) => { drop(k); if (k === "tabindex") fakeDocument.activeElement = null; };
await pressed();
assert.equal(fakeDocument.activeElement, cut(), "the redraw took the keyboard off the note");
key(cut(), "Enter");
await wait(30);
assert.ok(p.server.looked.includes("a"), "not dismissed");
assert.equal(keptOf(p.actions).part, "notes");
assert.equal(one(p, '.tab[data-tab="book"]').getAttribute("aria-current"), "page");
assert.equal(strip().inert, false);

// a gap that is not beside the thing is none, on a wide page as on a phone: the box lies over the strip
for (const phone of [true, false]) {
  p = await full(undefined, phone);
  set(p, ".strip", 0, 0, 360, 80);
  set(p, CARD, 0, 640, 360, 100);
  set(p, '.tab[data-tab="town"]', 0, 520, 360, 120);
  await pressed();
  await pressed();
  assert.equal(upNote(), "a");
  assert.deepEqual([noteBox().style["top"], noteBox().style["height"]], ["0px", "80px"], `it stands away from its thing${phone ? "" : " on a wide page"}`);
}

// a page with no strip on it (Rules) has nothing to lie over: the box takes the nearest gap, so that the note is read at all
p = await full(undefined, true);
set(p, ".strip", 0, 0, 0, 0);
set(p, CARD, 0, 640, 360, 100);
set(p, '.tab[data-tab="town"]', 0, 520, 360, 120);
await pressed();
await pressed();
assert.equal(upNote(), "a", "no strip and no side free: the note never shows");
assert.ok(parseFloat(noteBox().style["top"]!) < 520, "over what can be tapped");
assert.equal(noteBox().classList.contains("over-strip"), false);

// what has scrolled under the pinned strip can't be tapped, and doesn't keep the box off it; what lies over the strip does
for (const onTop of [false, true]) {
  p = await full(undefined, true);
  set(p, '.tab[data-tab="town"]', 0, 40, 360, 80);
  set(p, CARD, 0, 120, 360, 620);
  fakeDocument.under = onTop ? one(p, '.tab[data-tab="town"]') : strip();
  await pressed();
  await pressed();
  assert.equal(upNote(), onTop ? null : "a", onTop ? "the box covers what can be tapped" : "what is under the strip kept the box off it");
  fakeDocument.under = null;
}

// no strip and no gap for the first (ruling 634): it holds nobody back. The next that has a place shows; the first is neither told
// nor dismissed, has no ring meanwhile, and shows once there is room
p = await open([note("a", "card", card), note("b", "part", "mix")], { opened: { open_parts: ["mix", "book"], open_skills: [] } }, true);
Object.defineProperty(noteBox(), "offsetHeight", { configurable: true, get: () => (noteBox().textContent.includes("About a.") ? 500 : 60) });
noteBox().rect = { left: 0, top: 0, width: 240, height: 60, right: 240, bottom: 60 };
set(p, CARD, 0, 100, 360, 2000);
set(p, ".th", 10, 300);
await wait(5);
fakeDocument.body.dispatchEvent(new FakeEvent("click"));
await wait(5);
assert.equal(upNote(), "b", "the one with no place held the next back");
assert.deepEqual(ringed(), [one(p, ".th")]);
assert.equal(fakeDocument.body.querySelectorAll(".note").length, 1);
assert.equal(fakeDocument.body.querySelector(".note-said")!.textContent, "About b.");
noteBox().querySelector(".cross")!.click();
await wait(30);
assert.equal(upNote(), null);
assert.deepEqual(ringed(), [one(p, CARD)], "alone, it waits with its thing ringed");
set(p, CARD, 0, 700, 360, 40);
set(p, ".th", 10, 750);
fakeDocument.body.dispatchEvent(new FakeEvent("click"));
await wait(5);
assert.equal(upNote(), "a", "the skipped one didn't come once there was room");
