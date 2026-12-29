// The Book's ways about (SC52): the sheet of days and its arrows from 8 days on, a person's days opened in place, the Waiting
// part while a question is open, a finger turning the journal, only the Book's own people named, and what is open staying
// through a redraw.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FixtureServer } from "../../../fixtures/reset-server";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, until, wait, type Page } from "../page";

type Said = Wire["DayShown"]["said"];
const words = payload<Wire["BookShown"]>("book/visit_words");
const said = payload<Wire["DayShown"]>("book/day").said;
const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel).filter(seen);
const one = (p: Page, sel: string): FakeEl => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel} on screen`); return n; };
const titles = (p: Page): string[] => all(p, ".leaf-title").map((n) => n.textContent);
const texts = (p: Page, sel: string): string[] => all(p, sel).map((n) => n.textContent);
const open = async (p: Page, sel: string): Promise<void> => { one(p, sel).click(); await wait(5); };
const parts = (p: Page): string[] => all(p, ".book-part").map((n) => n.dataset["part"]!);
const redraw = async (p: Page): Promise<void> => { p.held.take(structuredClone(p.held.latest!)); await wait(5); };

/** The Book with `n` days, numbered from 2 as the town's are. */
function lasting(n: number): Wire["BookShown"] {
  const like = words.chapters.find((c) => c.part === "happened")!.pages[0]!;
  const days = Array.from({ length: n }, (_, d) => ({ ...like, page: `said_${d}`, title: `Day ${d + 2}`, day_number: d + 2 }));
  return { ...words, chapters: words.chapters.map((c) => (c.part === "happened" ? { ...c, pages: days } : c)) };
}

async function book(book: Wire["BookShown"], serving?: (server: FixtureServer) => void): Promise<Page> {
  const p = await page(["book/visit", "book/visit_words"], (s) => {
    s.book = () => Promise.resolve(book);
    s.day = ({ page_id }) => Promise.resolve({ kind: "day", page_id, said: said.map((l) => ({ ...l, line: `${page_id}_${l.line}`, text: `${page_id}: ${l.text}` })) });
    serving?.(s);
  });
  await open(p, '.tab[data-tab="book"]');
  return p;
}

// under 8 days there is no sheet and no arrows
let p = await book(lasting(7));
await open(p, '.book-part[data-part="happened"]');
assert.equal(all(p, ".bf-index .bf-day").length, 0);
assert.equal(all(p, ".bf-bar .bf-turn").length + all(p, ".bf-which").length, 0);

// from 8 they are there: every day by its number, the arrows a day back and on, dim where there is none
p = await book(lasting(8));
await open(p, '.book-part[data-part="happened"]');
const numbers = (): string[] => texts(p, ".bf-index .bf-day");
const marked = (): string[] => texts(p, '.bf-index .bf-day[aria-pressed="true"]');
const dim = (): boolean[] => all(p, ".bf-bar .bf-turn").map((n) => n.getAttribute("aria-disabled") === "true");
assert.deepEqual(numbers(), ["2", "3", "4", "5", "6", "7", "8", "9"]);
assert.deepEqual([marked(), dim()], [["9"], [false, true]]);
all(p, ".bf-bar .bf-turn")[0]!.click();
await wait(5);
assert.deepEqual([marked(), dim()], [["8"], [false, false]]);
assert.equal(all(p, ".chron-stretch")[0]!.dataset["page"], "said_6");

// the sheet is put up by its button, stays through a redraw, and a day pressed on it closes it and goes there
const sheet = (): boolean => one(p, ".bf").classList.contains("sheet-up");
await open(p, ".bf-which");
assert.ok(sheet());
await redraw(p);
assert.ok(sheet() && one(p, ".bf-which").getAttribute("aria-expanded") === "true", "a redraw put the sheet away");
await open(p, '.bf-index .bf-day[data-page="said_2"]');
assert.ok(!sheet());
assert.deepEqual(marked(), ["4"]);

// the Book's own people and no others: somebody the view has and the Book doesn't is not named
p = await book(lasting(2), (s) => {
  const real = s.open;
  s.open = async () => {
    const got = structuredClone(await real()) as Wire["Shown"];
    got.view.people.push({ ...got.view.people[0]!, person: "p_unmet", name: "Nobody Met" });
    return got;
  };
});
await open(p, '.book-part[data-part="people"]');
assert.deepEqual(texts(p, ".book-row .row-title").sort(), words.chapters.find((c) => c.part === "people")!.pages.map((q) => q.title).sort());

// a person's day opens under the numbers with their lines alone, and stays open through a redraw
await open(p, '.book-row[data-page="f_p00"]');
const theirs = said.filter((l) => l.person === "p00").map((l) => `said_1: ${l.text}`);
assert.ok(theirs.length > 0 && theirs.length < said.length, "control: theirs and others'");
assert.deepEqual(texts(p, ".leaf-days .bf-day"), ["2", "3"]);
const day = '.leaf-days .bf-day[data-page="said_1"]';
await open(p, day);
const lines = all(p, ".bf-said .chron-text");
assert.deepEqual(lines.map((l) => l.textContent), theirs);
const button = one(p, day);
await redraw(p);
assert.equal(one(p, day), button);
assert.equal(button.getAttribute("aria-expanded"), "true");
assert.deepEqual(all(p, ".bf-said .chron-text"), lines, "the lines were made again");

// pressed again it closes
await open(p, day);
assert.equal(all(p, ".bf-said").length, 0);
assert.equal(button.getAttribute("aria-expanded"), "false");

// "All of day 2" opens the chronicle at that day
await open(p, '.leaf-days .bf-day[data-page="said_0"]');
assert.equal(one(p, ".bf-said .quiet-button").textContent, "All of day 2");
await open(p, ".bf-said .quiet-button");
assert.equal(one(p, '.book-part[data-part="happened"]').getAttribute("aria-pressed"), "true");
assert.equal(all(p, ".chron-stretch")[0]!.dataset["page"], "said_0");

// Waiting is a part while the Book sends it, and goes with the last question even while it is up
const waits: Wire["BookShown"] = { ...words, chapters: [...words.chapters, { part: "waiting", title: "Waiting", pages: [] }] };
let now = waits;
p = await book(words, (s) => { s.book = () => Promise.resolve(now); });
assert.ok(parts(p).includes("waiting"));
await open(p, '.book-part[data-part="waiting"]');
assert.equal(all(p, ".waiting-list .question-row").length, 3);
now = { ...words, revision: "answered", chapters: words.chapters.filter((c) => c.part !== "waiting") };
const answered = structuredClone(p.held.latest!) as Wire["Shown"];
answered.view.book = { ...answered.view.book, revision: "answered" };
answered.view.questions = [];
p.held.take(answered);
await until(() => !parts(p).includes("waiting"));
assert.ok(!parts(p).includes("waiting"));
assert.equal(all(p, ".waiting-list").length, 0);
assert.equal(all(p, '.book-part[aria-pressed="true"]').length, 1, "another part is up");

// a finger drawn rightward turns the journal back a leaf, leftward on again, and one drawn down turns nothing
p = await book(words);
await open(p, '.book-part[data-part="journal"]');
const swipe = async (dx: number, dy: number): Promise<void> => {
  const at = (type: string, x: number, y: number): FakeEvent => Object.assign(new FakeEvent(type), { touches: [{ clientX: x, clientY: y }], changedTouches: [{ clientX: x, clientY: y }] });
  const node = one(p, ".book-open");
  node.dispatchEvent(at("touchstart", 200, 200));
  node.dispatchEvent(at("touchend", 200 + dx, 200 + dy));
  await wait(5);
};
const was = titles(p);
await swipe(120, 10);
const older = titles(p);
assert.ok(older.join() !== was.join(), "it didn't turn");
await redraw(p);
assert.deepEqual(titles(p), older, "a redraw turned it back");
await swipe(90, 150);
assert.deepEqual(titles(p), older);
await swipe(-120, 10);
assert.deepEqual(titles(p), was);
