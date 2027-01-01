// The notes with their cross (SC53).
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import { fakeDocument, type FakeEl } from "../fake-dom";
import { changed, noteBox, openStores, page, payload, pressed, set, upNote, wait, watching, type Page } from "./page";

type Shown = Wire["Shown"];
const hard = payload<Shown>("talk/hard");
const DISMISS = "Dismiss";

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => { const n = p.root.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const lookedNotes = (p: Page): string[] => p.server.looked.filter((id) => hard.view.notes.some((n) => n.line === id));
const answer = async (p: Page): Promise<void> => {
  one(p, ".question-row").click();
  one(p, "[data-answer]").click();
  p.main().click();
  await wait(80);
};

// one box for the whole page, also with the stores open: each note once, the next when one is dismissed
const notes = hard.view.notes;
const calm: Shown = { ...hard, view: { ...hard.view, questions: [] } };
let p = await page(["talk/hard"], (s) => { s.open = () => Promise.resolve(calm); });
const boxes = (): number => fakeDocument.body.querySelectorAll(".note").length;
set(p, '.tab[data-tab="stores"]');
await pressed();
assert.equal(boxes(), 1);
const first = upNote();
assert.ok(notes.some((n) => n.line === first), "no note is up by the Stores tab");
openStores(p.root);
assert.ok(all(p, ".store-row").length > 0, "the stores aren't open");
set(p, ".store-row");
await pressed();
assert.equal(boxes(), 1);

// the cross is named by the word, says so once, and the note stays gone in the next view
const cost: Wire["Price"] = { store: "s01", name: "pegs", one: "peg", need_units: 3_600_000, have_units: 36_000_000, laid_units: 0, gathering: null };
p = await page(["talk/hard", "talk/hard"], (s) => {
  const open = s.open.bind(s);
  s.open = async () => changed(await open(), (v) => ({ ...v, questions: v.questions.map((q) => ({ ...q, answers: q.answers.map((a) => ({ ...a, cost: [cost] })) })) }));
});
set(p, ".home-notes", 0, 100, 340, 0);
await pressed();
assert.equal(upNote(), "n4");
const cross = noteBox().querySelector(".cross")!;
assert.equal(cross.getAttribute("aria-label"), DISMISS);
cross.click();
await wait(5);
assert.ok(upNote() !== "n4");
await answer(p);
assert.deepEqual(p.server.asked.map((a) => a.action.kind), ["answer"]);
set(p, ".home-notes", 0, 100, 340, 0);
await pressed();
assert.ok(upNote() !== "n4", "the note is back");
assert.deepEqual(lookedNotes(p), ["n4"]);

// the answer's receipt is taken away by the same cross
const off = one(p, ".given .cross");
assert.equal(off.getAttribute("aria-label"), DISMISS);
off.click();
assert.equal(all(p, ".given").length, 0);

// loose notes are up one at a time, the next when one is dismissed
const quiet = payload<Shown>("talk/quiet");
const two: Shown = { ...quiet, view: { ...quiet.view, notes: [...quiet.view.notes, { line: "n9", text: "A second note.", beside: null, links: [], leads: null }] } };
p = await page(["talk/quiet"], (s) => { s.open = () => Promise.resolve(two); });
const loose = async (): Promise<string | null> => { set(p, ".home-notes", 0, 100, 340, 0); await pressed(); return upNote(); };
const off2 = async (): Promise<void> => { noteBox().querySelector(".cross")!.click(); await wait(1600); };
assert.equal(await loose(), "n1");
await off2();
assert.equal(await loose(), "n9");
await off2();
assert.equal(await loose(), null);

// a note that is dismissed is read again in the Book (SC53), whose words hold it from when it is first up
const gone = hard.view.notes.find((n) => n.line === "n4")!;
p = await page(["talk/hard"], (s) => {
  s.book = () => Promise.resolve({
    kind: "book", revision: hard.view.book.revision,
    chapters: [{ part: "journal", title: "Journal", pages: [{ page: "h9", title: "Told once", person: null, sketch: null, gone: [], decided: [], day_ids: [], stains: [], day_number: null, lines: [{ line: gone.line, voice: "telling", person: null, name: null, face: null, text: gone.text, links: [], struck: false, tap: null, leads: null }] }] }],
  });
});
set(p, ".home-notes", 0, 100, 340, 0);
await pressed();
noteBox().querySelector(".cross")!.click();
await wait(5);
assert.ok(upNote() !== "n4");
one(p, '.tab[data-tab="book"]').click();
await wait(10);
all(p, ".book-part").find((r) => r.dataset["part"] === "journal")!.click();
await wait(5);
assert.ok(one(p, ".book-leaf").textContent.includes(gone.text), "the dismissed note isn't in the Book");
