// A note is never taller than the room between the bars that are off limits (925): what doesn't fit scrolls inside it, the last line in
// sight cut through. Scrolling in it is no scroll of the page.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEl, FakeEvent, fakeDocument } from "../../fake-dom";
import { noteBox, page, payload, pressed, set, upNote, wait } from "../page";

const quiet = payload<Wire["Shown"]>("quiet");
const view: Wire["View"] = { ...quiet.view, questions: [], notes: [{ line: "a", text: "About a.", beside: { to: "part", id: "mix" }, links: [], leads: null }] };
let tall = 480, clock = 0;
/** The words are `tall` px of 20 px lines, or as tall as they are let be; the box has 20 px round them. */
const words = (box: FakeEl): number => Math.min(tall, parseFloat(box.querySelector(".note-words")?.style["maxHeight"] || "Infinity"));
Object.defineProperty(FakeEl.prototype, "offsetHeight", { configurable: true, get(this: FakeEl) {
  return this.matches(".note") ? words(this) + 20 : this.matches(".note-words") ? words(this.parentElement!) : this.rect.height;
} });

const p = await page(["quiet"], (s) => {
  Object.assign(window, { innerHeight: 740 });
  s.open = () => Promise.resolve({ ...quiet, view });
}, () => (clock += 10_000));
Object.assign(globalThis, { getComputedStyle: (n: FakeEl) => ({ position: "static", overflowY: n.style["overflowY"] ?? "", lineHeight: "20px" }) });
set(p, ".strip", 0, 0, 360, 300);
set(p, ".th", 10, 320, 200, 40);
await pressed();

const lines = (): FakeEl => noteBox().querySelector(".note-words")!;
const top = (): number => parseFloat(noteBox().style["top"]!);
assert.equal(upNote(), "a", "a note taller than the room never came");
// under its thing: from 370 to the screen's foot at 732
assert.equal(lines().style["maxHeight"], "330px", "half of the last line in sight isn't cut off");
assert.ok(noteBox().classList.contains("long"));
assert.ok(top() >= 370 && top() + noteBox().offsetHeight <= 732, `it stands at ${top()}`);
assert.equal(lines().getAttribute("tabindex"), "0", "the keyboard can't reach what scrolls");
assert.equal(lines().getAttribute("role"), null);

// a scroll inside it moves nothing
set(p, ".th", 10, 340, 200, 40);
const stood = top();
const inside = Object.assign(new FakeEvent("scroll"), { target: lines() });
fakeDocument.body.dispatchEvent(inside);
lines().dispatchEvent(new FakeEvent("scroll"));
await wait(200);
assert.equal(top(), stood, "a scroll inside the note placed it again");
assert.ok(fakeDocument.body.contains(noteBox()));

// one that fits is as it was
tall = 80;
set(p, ".th", 10, 320, 200, 40);
fakeDocument.body.dispatchEvent(new FakeEvent("resize"));
view.notes[0]!.line = "b";
await pressed();
assert.deepEqual([upNote(), lines().style["maxHeight"] ?? "", noteBox().classList.contains("long"), lines().getAttribute("tabindex")], ["b", "", false, null]);
