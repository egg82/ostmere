// An answer that can still be changed is a closed row: the question on one line and the answer that stands, opened by a tap (SC20).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { decidedRow } from "../../../src/reset/questions/changeable";
import type { ScreenContext } from "../../../src/reset/shell/screen";
import { wordIn, type WordId } from "../../../src/reset/shell/words";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";

const shown = payload<Wire["Shown"]>("thirty_cards");
const asked = payload<Wire["Shown"]>("questions").view.changeable[0]!;
const base = asked.answers[0]!;
const answer = (id: string, button: string, stands: boolean, units: number): Wire["Answer"] => ({ ...base, answer: id, button, stands, blocked: null, cost_work: 0, work_name: null, work_one: null,
  cost: units === 0 ? [] : [{ ...shown.view.stores[0]!, name: "pegs", one: "peg", store: "s01", laid_units: 0, need_units: units * 3_600_000, have_units: 0 }] });
const mine: Wire["Changeable"] = { ...asked, question: "q4", place: "town", beside: { to: "place", id: "town" }, paragraphs: [], row_line: "The mill wheel", in_full: ["Which way round?", "Say."],
  answers: [answer("a1", "Sunwise", true, 2), answer("a2", "Against", false, 3), answer("a3", "Neither", false, 0)] };
const who = shown.view.people.find((p) => p.at_place?.id !== "town")!;
const theirs: Wire["Changeable"] = { ...mine, question: "q5", place: "l1", beside: { to: "person", id: who.person } };
const decided = { ...shown, view: { ...shown.view, changeable: [mine, theirs],
  people: shown.view.people.map((p) => (p === who ? { ...p, at_place: { id: "l1", name: "The mill" } } : p)),
  screens: [...shown.view.screens, { ...shown.view.screens[0]!, screen: "map" as const }] } };

const all = (at: FakeEl, sel: string): FakeEl[] => at.querySelectorAll(sel);
const one = (at: FakeEl, sel: string): FakeEl => { const n = at.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const top = (row: FakeEl): FakeEl => one(row, ".decided-top");
const isOpen = (row: FakeEl): boolean => top(row).getAttribute("aria-expanded") === "true";

async function town(): Promise<Page> {
  const p = await page(["thirty_cards"], (s) => { s.open = () => Promise.resolve(decided); });
  one(p.root, '.tab[data-tab="town"]').click();
  await wait();
  return p;
}
const redraw = async (p: Page): Promise<void> => { p.held.take(changed(decided, (v) => ({ ...v, town: `${v.town}.` }))); await wait(); };
const rowOf = (p: Page): FakeEl => one(p.root, ".decided_here .changeable");

// closed: a real button with the question in its one line and the answer that stands, and no other answer and nothing to press beside it
let p = await town();
let row = rowOf(p);
assert.equal(top(row).tagName, "button");
assert.equal(top(row).type, "button");
assert.equal(isOpen(row), false);
assert.ok(row.shown().includes("The mill wheel") && row.shown().includes("Sunwise"), row.shown());
for (const not of ["Which way round?", "Say.", "Against", "Neither", "peg", "Change"]) assert.ok(!row.shown().includes(not), `closed says ${not}: ${row.shown()}`);

// a tap opens to the whole question and its answers, the chosen one marked, a price only where one is taken; a second closes
top(row).click();
assert.equal(isOpen(row), true);
assert.ok(row.shown().includes("Which way round?") && row.shown().includes("Say."));
assert.ok(!row.shown().includes("The mill wheel"), "opened, it asks the whole question and not the line");
const lines = all(row, ".changes li");
assert.deepEqual(lines.map((l) => [l.shown(), l.getAttribute("aria-current")]), [["Sunwise", "true"], ["Against 3 pegs", null], ["Neither", null]]);
for (const not of ["Change for", "for now", "Free"]) assert.ok(!row.shown().includes(not), row.shown());
top(row).click();
assert.equal(isOpen(row), false);
assert.ok(!row.shown().includes("Against"));
assert.ok(row.shown().includes("The mill wheel") && !row.shown().includes("Say."));

// open, and the keyboard on it, stay when the view is drawn again: on the town's own list, and by a person, whose row is made anew
async function place(): Promise<Page> {
  const there = await town();
  one(there.root, '.tab[data-tab="map"]').click();
  await wait();
  one(there.root, `.place-row[data-place="${theirs.place}"]`).click();
  await wait(80);
  return there;
}
for (const [went, at] of [[town, ".decided_here .changeable"], [place, ".place-person .changeable"]] as const) {
  p = await went();
  top(one(p.root, at)).click();
  top(one(p.root, at)).focus();
  await redraw(p);
  assert.equal(isOpen(one(p.root, at)), true, `${at} shut`);
  assert.equal(fakeDocument.activeElement, top(one(p.root, at)), `${at} lost the keyboard`);
  one(one(p.root, at), ".quiet-button").focus();
  await redraw(p);
  assert.equal(fakeDocument.activeElement, one(one(p.root, at), ".quiet-button"), `${at} lost the keyboard on Change`);
}

// "Change" goes the way it did, and the question's page says nothing of "for now"
p = await town();
row = rowOf(p);
top(row).click();
one(row, ".quiet-button").click();
await wait();
assert.equal(one(p.root, ".question-screen .question-text").dataset["question"], "q4");
assert.equal(p.root.querySelector(".question-screen .leave"), null);
assert.equal(p.server.asked.length, 0);

// one that can't be changed any more, for a caller that says so: it opens to the same, with nothing to press and no price
const ctx = { word: (id: WordId, b?: Record<string, string>) => wordIn(shown.view, id, b) } as ScreenContext;
document.body.append(decidedRow(ctx, { question: "q9", row_line: "The hat", in_full: ["Which hat?"], answers: [{ button: "Tall", stands: false }, { button: "Flat", stands: true }], fixed: true }));
const past = one(fakeDocument.body, `.changeable[data-question="q9"]`);
assert.ok(past.shown().includes("Flat") && !past.shown().includes("Tall"));
assert.ok(past.shown().includes("The hat") && !past.shown().includes("Which hat?"));
top(past).click();
assert.ok(past.shown().includes("Which hat?"));
assert.deepEqual(all(past, ".changes li").map((l) => [l.shown(), l.getAttribute("aria-current")]), [["Tall", null], ["Flat", "true"]]);
assert.equal(all(past, "button").length, 1);
