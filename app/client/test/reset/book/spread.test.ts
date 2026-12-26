// The journal (SC52): up at its newest page, or the first new one, turned by Back and Next and by the arrows, one page or a
// spread of two by the column's width, and read is what is on screen.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fakeDocument, FakeEvent, type FakeEl } from "../../fake-dom";
import type { Wire } from "../../../src/api/reset";
import { page, wait, type Page } from "../page";

const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel).filter(seen);
const one = (p: Page, sel: string): FakeEl => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel} on screen`); return n; };
const titles = (p: Page): string[] => all(p, ".leaf-title").map((n) => n.textContent);
const open = async (p: Page, sel: string): Promise<void> => { one(p, sel).click(); await wait(5); };
/** The bar's two arrows, back then on: false is dim. */
const there = (p: Page): boolean[] => all(p, ".bf-bar .bf-turn").map((n) => n.getAttribute("aria-disabled") !== "true");
const turn = (p: Page, by: -1 | 1): FakeEl => { const n = all(p, ".bf-bar .bf-turn")[by < 0 ? 0 : 1]; assert.ok(n, "no arrows on screen"); return n; };
const key = (n: FakeEl, name: string): void => { const e = new FakeEvent("keydown"); Object.assign(e, { key: name }); n.dispatchEvent(e); };
const [DOOR, KETTLE] = ["The green door", "What the kettle said"];

/** The page with the column so wide, and the measure of two pages at 640. */
async function book(names: string, wide: number): Promise<Page> {
  const p = await page([`book/${names}`, "book/visit_words"]);
  await open(p, '.tab[data-tab="book"]');
  Object.assign(p.root.querySelector(".book-open")!, { clientWidth: wide });
  Object.assign(p.root.querySelector(".spread-measure")!.children[0]!, { clientWidth: 640 });
  return p;
}

// one page: the part opens on the newest, with nowhere further on, and turns back to the first
let p = await book("read", 360);
await open(p, '.book-part[data-part="journal"]');
assert.equal(all(p, ".book-row").length, 0, "no list of titles");
assert.deepEqual(titles(p), [KETTLE]);
assert.deepEqual(there(p), [true, false]);
turn(p, -1).click();
await wait(5);
assert.deepEqual(titles(p), [DOOR]);
assert.deepEqual(there(p), [true, true]);

// by keyboard: the arrows turn it, and the keyboard is never left on what has gone
one(p, ".leaf-title").focus();
key(one(p, ".leaf-title"), "ArrowRight");
assert.deepEqual(titles(p), [KETTLE]);
assert.equal(fakeDocument.activeElement, one(p, ".leaf-title"));
turn(p, -1).focus();
key(turn(p, -1), "ArrowLeft");
assert.equal(fakeDocument.activeElement, turn(p, -1), "a button that stays keeps it");
turn(p, 1).focus();
turn(p, 1).click();
await wait(5);
assert.equal(fakeDocument.activeElement, turn(p, 1), "an arrow that has gone dim stays, and keeps it");

// two pages: pairs from the first, both read, and no other
p = await book("visit", 900);
await open(p, '.book-part[data-part="journal"]');
assert.deepEqual(titles(p), [DOOR, KETTLE]);
assert.deepEqual(p.server.looked, ["j3", "j4"]);
assert.equal(all(p, ".leaf-head .book-new").length, 2);
assert.deepEqual(there(p), [true, false]);
turn(p, -1).click();
await wait(5);
assert.equal(titles(p).length, 2);
assert.ok(!titles(p).includes(DOOR));
assert.deepEqual(there(p), [false, true]);
assert.deepEqual(p.server.looked, ["j3", "j4"], "the older two weren't new");

// one page reads the one it shows
p = await book("visit", 360);
assert.deepEqual(titles(p), [DOOR], "the tab leads to the first new page");
assert.deepEqual(p.server.looked, ["j3"]);

// after the newest of an odd number, the second leaf is bare
p = await page(["book/read", "book/visit_words"], (s) => {
  const real = s.book;
  s.book = async () => { const got = (await real()) as Wire["BookShown"]; return { ...got, chapters: got.chapters.map((c) => (c.part === "journal" ? { ...c, pages: c.pages.slice(1) } : c)) }; };
});
await open(p, '.tab[data-tab="book"]');
Object.assign(p.root.querySelector(".book-open")!, { clientWidth: 900 });
Object.assign(p.root.querySelector(".spread-measure")!.children[0]!, { clientWidth: 640 });
await open(p, '.book-part[data-part="journal"]');
assert.deepEqual(titles(p), [KETTLE]);
assert.equal(all(p, ".book-spread > .book-leaf").length, 2);

// the two leaves never scroll in themselves: the spread is as tall as the longer one, and .bf-page scrolls it
const bookCss = readFileSync("src/reset/css/book.css", "utf8");
const leafRules = bookCss.split("\n").filter((l) => /^ *\.book-spread[^{]*\{/.test(l));
assert.ok(leafRules.length >= 3 && !leafRules.some((l) => /overflow/.test(l)), "a leaf scrolls in itself");
assert.ok(/^\.book-spread \{[^}]* min-height: var\(--page-h\);/m.test(bookCss) && !/^\.book-spread \{[^}]*[ {;]height:/m.test(bookCss), "the spread grows with its longer page");

// a turned page is read from its top, wherever the last one was left
p = await book("visit", 900);
await open(p, '.book-part[data-part="journal"]');
const box = one(p, ".bf-page") as FakeEl & { scrollTop: number };
box.scrollTop = 200;
box.dispatchEvent(new FakeEvent("scroll"));
turn(p, -1).click();
await wait(5);
assert.equal(box.scrollTop, 0, "the page turned to starts at its top");
