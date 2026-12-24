// The Book (book/): every new page marked by name and counted, the tab's mark leading straight to the first, each mark gone
// when its page has been shown, and the line for when all are read (SC51); its parts, and what has gone from a person's page
// (SC52); a page with a sketch and one without (SC73). Its words are a request of their own, made once for each form of them.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FixtureServer } from "../../../fixtures/reset-server";
import type { FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const visit = payload<Wire["Shown"]>("book/visit").view;
const words = payload<Wire["BookShown"]>("book/visit_words");
const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel).filter(seen);
const one = (p: Page, sel: string): FakeEl => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel} on screen`); return n; };
const title = (p: Page): string | null => all(p, ".leaf-title")[0]?.textContent ?? null;
const mark = (p: Page): string => { const n = one(p, '.tab[data-tab="book"]').querySelector(".tab-new")!; return n.hidden ? "" : n.textContent.replace(/\D/g, ""); };
const marked = (p: Page): string[] => all(p, ".book-row").filter((r) => r.querySelector(".book-new") !== null).map((r) => r.dataset["page"]!);
const back = (p: Page): void => one(p, ".book-bar .quiet-button").click();
const events: { name: string; data: Record<string, unknown> }[] = [];
const scrolled: number[] = [];

async function book(names = ["book/visit", "book/visit_words"], change?: (server: FixtureServer) => void): Promise<Page> {
  const p = await page(names, change);
  Object.assign(window, { scrollTo: (_x: number, y: number) => { scrolled.push(y); }, scrollY: 0,
    umami: { track: (name: string, data: Record<string, unknown>) => { events.push({ name, data }); } } });
  return p;
}
async function tab(p: Page, id = "book"): Promise<void> {
  one(p, `.tab[data-tab="${id}"]`).click();
  await wait(5);
}
const open = async (p: Page, sel: string): Promise<void> => { one(p, sel).click(); await wait(5); };

// the visit: five new pages and a question. The mark counts them, and the Book's words aren't asked for until it is opened
let p = await book();
assert.equal(visit.book.new_page_ids.length, 5);
assert.equal(mark(p), "5");
assert.deepEqual(p.server.books, []);

// the tab leads straight to the first new page, which is read by being shown, and only it
events.length = 0;
await tab(p);
assert.equal(title(p), "The green door");
assert.deepEqual(p.server.books, [visit.book.revision]);
assert.deepEqual(p.server.looked, ["j3"]);
assert.equal(mark(p), "4");
assert.ok(all(p, ".leaf-head .book-new").length === 1, "the page says it is new");
// the report says which page was read, by its id and nothing of what it says
assert.deepEqual(events.filter((e) => e.name === "screen").at(-1)?.data["screen"], "book/j3");
assert.ok(!JSON.stringify(events).includes("green"), "words in a report");

// the parts stand in one row beside the title, over the open page too, and tapping one leaves the page
assert.equal(one(p, ".book-head").children[0]!.textContent, "Book");
assert.equal(all(p, ".book-head .book-parts").length, 1);
assert.equal(one(p, '.book-part[aria-pressed="true"]').dataset["part"], "journal");

// back is the front: how many are new, and each of them marked by name
back(p);
await wait(5);
assert.equal(title(p), null);
assert.equal(one(p, ".book-tally").textContent, "4 new pages");
assert.deepEqual(marked(p), ["j4"]);
assert.equal(one(p, '.book-row[data-page="j4"] .row-title').textContent, "What the kettle said");
await open(p, '.book-part[data-part="people"]');
assert.deepEqual(marked(p), ["f_p01", "f_p00"]);

// asked again with nothing changed: no request, and the same rows stand there
const row = one(p, ".book-row");
await tab(p, "town");
p.held.take(structuredClone(p.held.latest!));
one(p, '.tab[data-tab="book"]');
assert.equal(p.server.books.length, 1);

// each mark clears when its page has been shown, "Next" goes to the next of them, and then the Book says all are read
await tab(p);
assert.equal(title(p), "What the kettle said", "the tab again: the first that is still new");
for (const name of ["Orla Attercliffe", "Bertrand Attercliffe", "The long fence"]) {
  await open(p, ".book-bar .main-button");
  assert.equal(title(p), name);
}
assert.deepEqual(p.server.looked, ["j3", "j4", "f_p00", "f_p01", "w1"]);
assert.equal(mark(p), "");
back(p);
await wait(5);
assert.equal(one(p, ".book-tally").textContent, "You've read every page.");
assert.equal(all(p, ".first-new").length, 0);
assert.deepEqual(marked(p), []);
assert.ok(row);

// words that have moved are asked for again
const moved = structuredClone(p.held.latest!) as Wire["Shown"];
moved.view.book = { revision: "other", new_page_ids: [] };
p.held.take(moved);
await wait(5);
assert.equal(p.server.books.length, 2);

// a list is built once: the same nodes after a view that changes nothing of the Book
p = await book(["book/read", "book/visit_words"]);
await tab(p);
assert.equal(title(p), null);
assert.equal(one(p, '.book-part[aria-pressed="true"]').dataset["part"], "happened", "with nothing new it opens on the chronicle");
await open(p, '.book-part[data-part="journal"]');
const first = one(p, ".book-row");
p.held.take(structuredClone(p.held.latest!));
assert.equal(one(p, ".book-row"), first);
assert.equal(p.server.books.length, 1);

// a person's page: what is known now, and that something has gone, only where the Book says so; one with a sketch and one without
await open(p, '.book-part[data-part="people"]');
await open(p, '.book-row[data-page="f_p01"]');
assert.ok(one(p, ".book-gone").textContent.includes("is gone from this page"));
assert.equal(all(p, ".leaf-head .face").length, 1);
back(p);
await wait(5);
await open(p, '.book-row[data-page="f_p00"]');
assert.equal(all(p, ".book-gone").length, 0);
assert.equal(all(p, ".book-line").length, 3);
back(p);
await wait(5);
await open(p, '.book-part[data-part="journal"]');
await open(p, '.book-row[data-page="j3"]');
assert.equal(all(p, "img.book-sketch").length, 1);
back(p);
await wait(5);
await open(p, '.book-row[data-page="j2"]');
assert.equal(all(p, ".book-sketch").length, 0);
assert.deepEqual(one(p, ".book-leaf").children.map((c) => c.className), ["leaf-head", "book-line"], "room kept for a sketch there isn't");

// a part that hasn't opened isn't shown
p = await book(undefined, (server) => { server.book = () => Promise.resolve({ ...words, chapters: words.chapters.filter((c) => c.part !== "long_work") }); });
await tab(p);
back(p);
await wait(5);
assert.deepEqual(all(p, ".book-part").map((n) => n.dataset["part"]), ["happened", "journal", "done", "people", "notes", "waiting"]);

// words that don't come are asked for again when told to, and the tab still leads to the first new page
let lost = 1;
p = await book(undefined, (server) => { const real = server.book; server.book = () => (lost-- > 0 ? Promise.reject(new Error("no answer")) : real()); });
await tab(p);
assert.equal(title(p), null);
await open(p, ".book-lost .quiet-button");
assert.equal(title(p), "The green door");

// a report that doesn't arrive is made again the next time the page is drawn
let told = 0;
p = await book(undefined, (server) => { server.look = () => { told += 1; return Promise.reject(new Error("no answer")); }; });
await tab(p);
await wait(5);
p.held.take(structuredClone(p.held.latest!));
assert.equal(told, 2);

// the Book at its fullest: one request for hundreds of pages
p = await book(["book/full", "book/full_words"]);
const full = payload<Wire["Shown"]>("book/full").view.book.new_page_ids;
assert.equal(mark(p), String(full.length));
await tab(p);
back(p);
await wait(5);
assert.equal(all(p, ".book-row").length, 260);
assert.equal(one(p, ".book-tally").textContent, `${full.length - 1} new pages`);
assert.equal(p.server.books.length, 1);

// the finished cards are a plain list of names, with nothing to tap
p = await book();
await tab(p);
await open(p, '.book-part[data-part="done"]');
assert.deepEqual(all(p, ".done-row").map((n) => n.textContent), words.chapters.find((c) => c.part === "done")!.pages.map((q) => q.title));
assert.equal(all(p, ".book-body button").length, 0);

// the notes are one running page, up as soon as their part is, read by being shown, and with no list to go back to
const notes = words.chapters.find((c) => c.part === "notes")!.pages[0]!;
p = await book(undefined, (server) => { const real = server.open; server.open = async () => { const got = structuredClone(await real()) as Wire["Shown"]; got.view.book.new_page_ids = [notes.page]; return got; }; });
await tab(p, "town");
assert.equal(mark(p), "1");
await tab(p);
assert.equal(one(p, '.book-part[aria-pressed="true"]').dataset["part"], "notes", "the first new page");
assert.deepEqual(all(p, ".book-line").map((n) => n.textContent), notes.lines.map((l) => l.text));
assert.deepEqual(p.server.looked, [notes.page]);
assert.equal(all(p, ".book-bar .quiet-button").length, 0);
await open(p, '.book-part[data-part="happened"]');
await open(p, '.book-part[data-part="notes"]');
assert.equal(all(p, ".book-line").length, notes.lines.length, "its part shows them at once");
assert.equal(all(p, ".book-row").length, 0);
