// Done, with the town's long work (SC52): over the finished cards, under a heading each, no part of its own; alone with no
// card finished; and without it the names alone.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const words = payload<Wire["BookShown"]>("book/visit_words");
const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel).filter(seen);
const texts = (p: Page, sel: string): string[] => all(p, sel).map((n) => n.textContent);
const press = async (p: Page, sel: string): Promise<void> => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel} on screen`); n.click(); await wait(5); };
const chapter = (part: Wire["Chapter"]["part"]): Wire["Chapter"] => words.chapters.find((c) => c.part === part)!;

async function done(chapters: (c: Wire["Chapter"]) => Wire["Chapter"] | null): Promise<Page> {
  const p = await page(["book/visit", "book/visit_words"], (server) => {
    server.book = () => Promise.resolve({ ...words, chapters: words.chapters.map(chapters).filter((c) => c !== null) });
  });
  Object.assign(window, { scrollTo: () => undefined, scrollY: 0 });
  await press(p, '.tab[data-tab="book"]');
  await press(p, '.book-part[data-part="done"]');
  return p;
}

const work = chapter("long_work"), cards = chapter("done").pages.map((q) => q.title);
const said = work.pages.flatMap((q) => q.lines.map((l) => l.text));
assert.ok(said.length > 0 && cards.length > 0);

let p = await done((c) => c);
assert.equal(all(p, '.book-part[data-part="long_work"]').length, 0, "no part of its own");
assert.deepEqual(texts(p, ".bf-done .leaf-sub"), [work.title, "Finished"]);
assert.deepEqual(texts(p, ".bf-done p"), said);
assert.deepEqual(texts(p, ".bf-done .done-row"), cards);

p = await done((c) => (c.part === "done" ? { ...c, pages: [] } : c));
assert.deepEqual(texts(p, ".bf-done .leaf-sub"), [work.title], "no card finished: no heading for them");
assert.deepEqual(texts(p, ".bf-done p"), said);

p = await done((c) => (c.part === "long_work" ? null : c));
assert.equal(all(p, ".leaf-sub").length, 0, "the names alone");
assert.deepEqual(texts(p, ".done-row"), cards);
