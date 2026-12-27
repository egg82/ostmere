// Faults seen on the pictures: a tab's name breaking, a place's name under its own cards, the stores'
// tile squeezed by Back, the mix page's top line against the screen's edge, a store's note twice, a crew's day called as a person's, and the mix page's slider under the screen's edge. The fake DOM lays nothing out, so what
// only a layout shows is held to its rule in the stylesheet; the widths are measured in a browser.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../src/api/reset";
import { fakeDocument, type FakeEl } from "../fake-dom";
import { page, payload, pressed, set, upNote, wait, type Page } from "./page";

const css = (name: string): string => readFileSync(`src/reset/css/${name}.css`, "utf8");
assert.ok(/^\.tab-word, \.tab-new \{ white-space: nowrap; \}$/m.test(css("work")));
assert.ok(/^\.th-next \{ flex: none; max-width: none; white-space: nowrap; \}$/m.test(css("phone").replace(/^ +/gm, "")), "Next and its count stay on one line");
assert.ok(/^\.tab \{[^}]*flex-wrap: wrap-reverse;[^}]*font-size: min\(var\(--t-body\), 6vw\);/m.test(css("work")));
assert.ok(/^@media \(max-width: 30rem\) \{\n {2}\.head-tiles > \.head-back \{ flex: 1 0 100%;/m.test(css("head")));
assert.ok(/^\.mix-page \{[^}]*height: calc\(100dvh - var\(--head-h, 0px\)\);/m.test(css("mixes")));
assert.ok(/^@media \(max-width: 47\.99rem\) \{\n {2}\.page-head:has\(~ \* \.mix-page\) \{ display: none; \}/m.test(css("mixes")), "on a phone the editor has the whole screen");
assert.ok(/^\.mt-top > \.mt-name \{[^}]*min-width: 0;[^}]*overflow-wrap: anywhere;/m.test(css("mixes")), "a long name never breaks an open row");
assert.ok(/^\.row-nudge \{[^}]*width: 3rem; min-height: 2\.75rem;/m.test(css("mixes")) && /^\.mix-grips \{ display: none; \}$/m.test(css("mixes")), "44 px to tap, and nothing to drag on a phone");
assert.ok(/^@media \(min-width: 48rem\) \{\n {2}\.mix-page \{ width: 100%; max-width: 36rem;/m.test(css("mixes")), "a column on a wide page");
assert.ok(/^\.mix-day \{[^}]*overflow-x: clip;/m.test(css("mixes")), "a grip at the track's end, which reaches past it, never lets the page move sideways");

// large text: a build's time goes under with every other tile's, and the foot's two cells take a line each before a word breaks
assert.ok(/^@container \(max-width: 17em\) \{\n(?: {2}.*\n)*? {2}[^\n{]*\.work-card\.build > \.card-tap > \.card-foot[^\n{]*\{ grid-area: 3 \/ 1;/m.test(css("work")), "a build's time stands over its name");
assert.ok(/^ {2}\.rail > \.foot \{[^}]*display: flex; flex-wrap: wrap;/m.test(css("foot")), "the foot's words break");

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => { const n = p.root.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const hard = payload<Wire["Shown"]>("place/hard").view;
const names = hard.places.map((x) => x.name);

// a card on a place's own page doesn't say the place; on the work page it does
let p = await page(["place/hard"]);
const under = (sel: string): string[] => all(p, `${sel} .card-place`).map((n) => n.textContent).filter((t) => names.some((name) => t.includes(name)));
assert.ok(under(".work-page").length > 0, "no card names its place on the work page");
// the keys go the way the eye does: the tile, its plus, its dots
for (const tile of all(p, ".work-page .work-card")) assert.deepEqual(tile.children.map((c) => String(c.className).split(" ").at(-1)).filter((c) => c === "card-tap" || c === "card-queue" || c === "card-more"), ["card-tap", "card-queue", "card-more"]);
one(p, '.tab[data-tab="map"]').click();
one(p, '.place-row[data-place="l1"]').click();
assert.ok(all(p, ".visit-page .work-card").length > 0, "no cards on the place's page");
assert.deepEqual(under(".visit-page"), []);
one(p, ".visit-page > .foot-bar > button").click();
await wait(10);

// a crew's day has its own word, a person's theirs
one(p, '.tab[data-tab="town"]').click();
const crew = hard.days.find((d) => d.kind === "crew")!, person = hard.days.slice(1).find((d) => d.kind === "person")!;
assert.equal(one(p, `.to-person[data-owner="${crew.owner}"] .person-said`).textContent, crew.name);
assert.equal(one(p, `.to-person[data-owner="${crew.owner}"] .heard-only`).textContent, `${crew.name}: a day's work`);
one(p, `.town-tile .person-main[data-person="${person.owner}"]`).click();
assert.equal(one(p, `.person-sheet .to-person[data-owner="${person.owner}"] .heard-only`).textContent, `${person.name}'s day`);

// a store's note is in the one box, once: by the head's tiles while the stores are folded away, at the store's row on the town
const talk = payload<Wire["Shown"]>("talk/hard");
const note = talk.view.notes.find((n) => n.beside?.to === "store")!;
p = await page(["talk/hard"], (s) => { s.open = () => Promise.resolve({ ...talk, view: { ...talk.view, notes: [note], questions: [] } }); });
const by = async (sel: string): Promise<void> => {
  set(p, sel);
  await pressed();
  assert.equal(upNote(), note.line);
  assert.equal(fakeDocument.body.querySelectorAll(".note").length, 1);
  assert.deepEqual(all(p, ".noted"), [one(p, sel)]);
};
await by(".head-tiles");
one(p, '.tab[data-tab="town"]').click();
for (const n of p.root.querySelectorAll(".head-tiles")) n.rect = { left: 0, top: 0, width: 0, height: 0, right: 0, bottom: 0 };
await by(`.store-row[data-store="${note.beside!.id}"]`);
