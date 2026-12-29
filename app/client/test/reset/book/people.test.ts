// A person's page: what they asked with the answer that stands, and the days they spoke, each with its way to the chronicle at that
// day and the way back to the page (SC52, SC60).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel).filter(seen);
const one = (p: Page, sel: string): FakeEl => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel} on screen`); return n; };
const title = (p: Page): string | null => all(p, ".leaf-title")[0]?.textContent ?? null;
const open = async (p: Page, sel: string): Promise<void> => { one(p, sel).click(); await wait(5); };

const asked: string[] = [];
const words = payload<Wire["BookShown"]>("book/visit_words");
const many = Array.from({ length: 9 }, (_, i) => ({ ...words.chapters.find((c) => c.part === "happened")!.pages[0]!, page: `said_${i}`, title: `Day ${i + 2}`, day_number: i + 2 }));
const book: Wire["BookShown"] = { ...words, chapters: words.chapters.map((c) => (c.part === "happened" ? { ...c, pages: many } : c)) };
const p = await page(["book/visit", "book/visit_words"], (s) => {
  s.book = () => Promise.resolve(book);
  const day = s.day.bind(s);
  s.day = (sent) => { asked.push(sent.page_id); return day(sent); };
});
await open(p, '.tab[data-tab="book"]');
await open(p, '.book-part[data-part="people"]');
await open(p, '.book-row[data-page="f_p00"]');
assert.equal(title(p), "Orla Attercliffe");
// what was answered is a closed row, one that can't be changed any more too: its one line and the answer, which a tap opens
const row = one(p, ".leaf-decided .changeable");
assert.equal(row.querySelector(".decided-top")!.getAttribute("aria-expanded"), "false");
assert.ok(row.shown().includes("The small brush") && row.shown().includes("Keep it"), row.shown());
assert.ok(!row.shown().includes("Orla wants"), row.shown());
one(p, ".leaf-decided .decided-top").click();
assert.ok(row.shown().includes("Orla wants the small brush gone."), row.shown());
assert.deepEqual(all(p, ".leaf-days .bf-day").map((b) => b.textContent), ["2", "3"]);

asked.length = 0;
await open(p, '.leaf-days .bf-day[data-page="said_1"]');
await open(p, ".bf-said .quiet-button");
assert.equal(title(p), null, "the page has given way to the chronicle");
assert.equal(one(p, '.book-part[data-part="happened"]').getAttribute("aria-pressed"), "true");
assert.equal(all(p, ".chron-stretch")[0]?.dataset["page"], "said_1", "it opens at the day");
assert.ok(asked.includes("said_1") && !asked.includes("said_8"), `and asks for no day far from it: ${asked}`);

// Back is the person's page, and Back again the list
history.back();
await wait(5);
assert.equal(title(p), "Orla Attercliffe");
history.back();
await wait(5);
assert.equal(title(p), null);
await open(p, '.book-row[data-page="f_p03"]');
assert.equal(all(p, ".leaf-part").length, 0, "nothing asked and no days: neither heading");

// the chronicle's own button is at its newest day again
await open(p, '.book-part[data-part="happened"]');
assert.equal(all(p, ".chron-stretch").at(-1)?.dataset["page"], "said_8");
