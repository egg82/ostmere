// In a spread a day that doesn't fit runs on to the next page (SC73): the title on its first, the count by pages, read at its
// last. fake-dom draws nothing, so a page here is as tall as its letters, plus 10 for a title, and the room is 100.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEl } from "../../fake-dom";
import { page, wait, type Page } from "../page";

const tall = (n: FakeEl): number => (n.className.includes("book-spread") ? 100
  : n.querySelectorAll(".book-line").reduce((h, l) => h + l.textContent.length, n.querySelectorAll(".leaf-head").length * 10));
Object.defineProperty(FakeEl.prototype, "offsetHeight", { configurable: true, get(this: FakeEl) { return tall(this); } });

const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel).filter(seen);
const open = async (p: Page, sel: string): Promise<void> => { all(p, sel)[0]!.click(); await wait(5); };
const leaves = (p: Page): string[] => all(p, ".book-spread > .book-leaf").map((l) => l.querySelectorAll(".book-line").map((n) => n.textContent.trim()[0]).join(""));
const titles = (p: Page): number => all(p, ".leaf-title").filter((n) => !n.className.includes("heard-only")).length;
const turn = async (p: Page, by: -1 | 1): Promise<void> => { all(p, ".bf-bar .bf-turn")[by < 0 ? 0 : 1]!.click(); await wait(5); };
const at = (p: Page): string => all(p, ".bf-at")[0]!.textContent;
const sentence = (first: string): string => `${first}${"o".repeat(37)}. `;   // 40 letters

async function book(wide: number): Promise<Page> {
  const p = await page(["book/visit", "book/visit_words"], (s) => {
    const real = s.book;
    s.book = async () => {
      const got = (await real()) as Wire["BookShown"];
      const day = (of: Wire["BookPage"], text: string): Wire["BookPage"] => ({ ...of, sketch: null, lines: [{ ...of.lines[0]!, text, links: [] }] });
      return { ...got, chapters: got.chapters.map((c) => (c.part === "journal"
        ? { ...c, pages: [day(c.pages[2]!, sentence("A")), day(c.pages[3]!, ["B", "C", "D", "E", "F"].map(sentence).join(""))] } : c)) };
    };
  });
  await open(p, '.tab[data-tab="book"]');
  Object.assign(p.root.querySelector(".book-open")!, { clientWidth: wide });
  Object.assign(p.root.querySelector(".spread-measure")!.children[0]!, { clientWidth: 640 });
  return p;
}

let p = await book(900);
await open(p, '.book-part[data-part="journal"]');
assert.deepEqual(leaves(p), ["A", "B"], "a sentence a page here but for the first, under its title");
assert.equal(titles(p), 2);
assert.ok(at(p).includes("2") && at(p).includes("4"), `the count is of pages: ${at(p)}`);
assert.deepEqual(p.server.looked, ["j3"], "a day isn't read before its last page");

await turn(p, 1);
assert.equal(leaves(p).length, 2);
assert.equal(titles(p), 0, "the title is on the first page only");
assert.equal(p.root.querySelectorAll(".journal-marks").length, 0, "and the marks");
assert.deepEqual(p.server.looked, ["j3", "j4"]);
await turn(p, -1);
assert.deepEqual(leaves(p), ["A", "B"]);

// "Next new" goes on through a new day that is up, to its last page
p = await book(900);
await open(p, '.book-part[data-part="journal"]');
await open(p, ".bf-next");
assert.equal(titles(p), 0);
assert.deepEqual(p.server.looked, ["j3", "j4"]);
await turn(p, -1);

// with nothing new it opens at its end, where the newest is
await turn(p, 1);
await open(p, '.book-part[data-part="happened"]');
await open(p, '.book-part[data-part="journal"]');
assert.equal(titles(p), 0);
assert.equal(leaves(p)[1], "F");

// one page wide, a day is one page, whole
p = await book(360);
await open(p, '.book-part[data-part="journal"]');
await turn(p, 1);
assert.deepEqual(all(p, ".book-line").length, 1);
assert.equal(all(p, ".book-spread > .book-leaf").length, 0);
assert.equal(titles(p), 1);
assert.ok(at(p).includes("2"));
