// A note's copy in the Book leads where the note leads, and is plain words once that isn't there to open (SC2, SC53).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const words = payload<Wire["BookShown"]>("book/visit_words");
const notes = words.chapters.find((c) => c.part === "notes")!.pages[0]!;
const [first, second] = notes.lines as [Wire["BookLine"], Wire["BookLine"]];
const view = payload<Wire["Shown"]>("book/visit").view;
/** The Book with its first note leading to `leads`. */
const led = (leads: Wire["Beside"] | null, revision = view.book.revision): Wire["BookShown"] => ({
  ...words, revision,
  chapters: words.chapters.map((c) => (c.part !== "notes" ? c : { ...c, pages: [{ ...notes, lines: [{ ...first, leads }, second] }] })),
});

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const press = async (p: Page, sel: string): Promise<void> => { p.root.querySelector(sel)!.click(); await wait(20); };
const line = (p: Page, l: Wire["BookLine"]): FakeEl => all(p, ".book-line").find((n) => n.textContent === l.text)!;
const plain = (p: Page, l: Wire["BookLine"], why: string): void => {
  assert.ok(line(p, l), `${why}: its words are gone`);
  assert.equal(line(p, l).querySelectorAll("button, .way").length, 0, why);
};
async function notesOpen(book: () => Wire["BookShown"]): Promise<Page> {
  const p = await page(["book/visit", "book/visit_words"], (s) => { s.book = () => Promise.resolve(book()); });
  await press(p, '.tab[data-tab="book"]');
  await press(p, '.book-part[data-part="notes"]');
  return p;
}

let now = led({ to: "tab", id: "rules" });
let p = await notesOpen(() => now);
plain(p, second, "a note that leads nowhere");
assert.equal(line(p, first).querySelector(".way")?.textContent, first.text, "the whole note is the way");

// its thing goes while the page is open: the Book is asked for again and the copy is plain words
now = led(null, "other");
p.held.take({ kind: "view", view: { ...view, actions: view.actions + 1, book: { ...view.book, revision: "other" } } });
await wait(80);
plain(p, first, "once its thing is gone");

// and one the page has no page for is plain words too
p = await notesOpen(() => led({ to: "place", id: "no_such_place" }));
plain(p, first, "a place with no page");

p = await notesOpen(() => led({ to: "tab", id: "rules" }));
line(p, first).querySelector(".way")!.click();
await wait(20);
assert.equal(all(p, ".tab").find((t) => t.getAttribute("aria-current") === "page")?.dataset["tab"], "rules");
