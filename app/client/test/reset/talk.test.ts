// What is said beside the work: this visit's talk, and the notes with their cross (SC48, SC49, SC53).
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import { fakeDocument, type FakeEl } from "../fake-dom";
import { page, payload, wait, watching, type Page } from "./page";

type Shown = Wire["Shown"];
const hard = payload<Shown>("talk/hard");
const DISMISS = "Dismiss";

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => { const n = p.root.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const tab = (p: Page): string | undefined => all(p, ".tab").find((t) => t.getAttribute("aria-current") === "page")?.dataset["tab"];
const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
/** How often each note is on screen. The stores keep theirs in their rows while folded away, out of sight. */
const noted = (p: Page): number[] => hard.view.notes.map((n) => all(p, `[data-note="${n.line}"]`).filter(seen).length);
const lookedNotes = (p: Page): string[] => p.server.looked.filter((id) => hard.view.notes.some((n) => n.line === id));
const answer = async (p: Page): Promise<void> => {
  one(p, ".question-row").click();
  one(p, "[data-answer]").click();
  p.main().click();
  await wait(80);
};

// talk is on the home screen, and never on a question screen
let p = await page(["talk/hard"]);
assert.equal(all(p, ".talk-line").length, 3);
one(p, ".question-row").click();
assert.ok(p.root.querySelector(".question-screen"), "the question isn't up");
assert.equal(all(p, ".talk-line").length, 0, "talk on a question screen");

// what comes into view together is told once, all together
{
  watching.length = 0;
  const told: string[][] = [];
  p = await page(["talk/hard"], (s) => { const look = s.look; s.look = (r) => { if (r.talk_ids?.length) told.push(r.talk_ids); return look(r); }; });
  for (const w of watching) { const lines = [...w.on].filter((n) => n.querySelector(".talk-line")); if (lines.length > 0) w.sees(...lines); }
  one(p, '[data-tab="town"]').click();
  assert.deepEqual(told, [hard.view.talk.map((l) => l.line)]);
}

// nor on a scene
const playing: Shown = { ...hard, view: { ...hard.view, scene: payload<Shown>("home/hard").view.scene } };
p = await page(["talk/hard"], (s) => { s.open = () => Promise.resolve(playing); });
assert.ok(p.root.querySelector(".scene-screen"), "the scene isn't up");
assert.equal(all(p, ".talk-line").length, 0, "talk on a scene");

// a tap on who speaks, or on a told line that names one thing, goes there
for (const name of ["talk/hard", "talk/raid"]) {
  p = await page([name]);
  assert.equal(tab(p), "work");
  const line = one(p, ".talk-line");
  assert.equal(line.tagName.toLowerCase(), "button", `${name}: the line can't be tapped`);
  line.click();
  assert.equal(all(p, ".visit-page").length, 1, `${name}: the tap went nowhere`);
}

// each note once on a screen, also with the stores open
p = await page(["talk/hard"]);
assert.deepEqual(noted(p), [1, 1, 1, 1]);
one(p, '.head-tile[data-card="stores"]').click();
assert.ok(all(p, ".store-row").length > 0, "the stores aren't open");
assert.deepEqual(noted(p), [1, 1, 1, 1]);

// the cross is named by the word, says so once, and the note stays gone in the next view
p = await page(["talk/hard", "talk/hard"]);
const cross = one(p, '.home-notes [data-note="n4"] .cross');
assert.equal(cross.getAttribute("aria-label"), DISMISS);
cross.click();
await wait(5);
assert.equal(all(p, '[data-note="n4"]').length, 0);
await answer(p);
assert.deepEqual(p.server.asked.map((a) => a.action.kind), ["answer"]);
assert.equal(all(p, '[data-note="n4"]').length, 0, "the note is back");
assert.deepEqual(lookedNotes(p), ["n4"]);

// the answer's receipt is taken away by the same cross
const off = one(p, ".given .cross");
assert.equal(off.getAttribute("aria-label"), DISMISS);
off.click();
assert.equal(all(p, ".given").length, 0);

// loose notes are up one at a time, the next when one is dismissed
const quiet = payload<Shown>("talk/quiet");
const two: Shown = { ...quiet, view: { ...quiet.view, notes: [...quiet.view.notes, { line: "n9", text: "A second note.", beside: null, links: [] }] } };
p = await page(["talk/quiet"], (s) => { s.open = () => Promise.resolve(two); });
const loose = (): (string | undefined)[] => all(p, ".home-notes .note").map((n) => n.dataset["note"]);
assert.deepEqual(loose(), ["n1"]);
one(p, ".home-notes .cross").click();
assert.deepEqual(loose(), ["n9"]);
one(p, ".home-notes .cross").click();
assert.deepEqual(loose(), []);
assert.equal(fakeDocument.body.querySelectorAll(".note").length, 0);

// a note that is dismissed is read again in the Book (SC53), whose words hold it from when it is first up
const gone = hard.view.notes.find((n) => n.line === "n4")!;
p = await page(["talk/hard"], (s) => {
  s.book = () => Promise.resolve({
    kind: "book", revision: hard.view.book.revision,
    chapters: [{ part: "journal", title: "Journal", pages: [{ page: "h9", title: "Told once", person: null, sketch: null, gone: [], lines: [{ line: gone.line, voice: "telling", person: null, name: null, face: null, text: gone.text, links: [], struck: false, tap: null }] }] }],
  });
});
one(p, '.home-notes [data-note="n4"] .cross').click();
await wait(5);
assert.equal(all(p, '[data-note="n4"]').length, 0);
one(p, '.tab[data-tab="book"]').click();
await wait(10);
all(p, ".book-row").find((r) => r.dataset["page"] === "h9")!.click();
await wait(5);
assert.ok(one(p, ".book-leaf").textContent.includes(gone.text), "the dismissed note isn't in the Book");
