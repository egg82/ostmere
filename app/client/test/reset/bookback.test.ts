// Back from what a page of the Book leads to (SC2): the same page or list, where it was.
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import type { FakeEl } from "../fake-dom";
import { page, payload, wait, type Page } from "./page";

const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel).filter(seen);
const one = (p: Page, sel: string): FakeEl => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel} on screen`); return n; };
const title = (p: Page): string | null => all(p, ".leaf-title")[0]?.textContent ?? null;
const back = (p: Page): void => one(p, ".book-bar .quiet-button").click();
const scrolled: number[] = [];
const retreat = async (): Promise<void> => { history.back(); await wait(5); };
const open = async (p: Page, sel: string): Promise<void> => { one(p, sel).click(); await wait(5); };

// the goal waits on a card of the work page
const visit = payload<Wire["Shown"]>("book/visit");
const card = visit.view.cards.find((c) => c.group !== null)!.card;
const shown: Wire["Shown"] = { ...visit, view: { ...visit.view, goal: { text: "Go there", links: [{ to: "card", id: card, words: "there" }] } } };
const p = await page(["book/visit", "book/visit_words"], (s) => { s.open = () => Promise.resolve(shown); });
Object.assign(window, { scrollTo: (_x: number, y: number) => { scrolled.push(y); }, scrollY: 0 });
await open(p, '.tab[data-tab="book"]');
back(p);
await wait(5);

// a name in a page is a link: back returns to the page where it was, and again to the list where it was
Object.assign(window, { scrollY: 500 });
await open(p, '.book-row[data-page="j3"]');
Object.assign(window, { scrollY: 120 });
await open(p, ".book-line .way");
assert.equal(title(p), null);
assert.equal(all(p, ".book-screen").length, 0, "the place isn't up");
scrolled.length = 0;
await retreat();
assert.equal(title(p), "The green door");
assert.equal(scrolled.at(-1), 120);
await retreat();
assert.equal(title(p), null);
assert.equal(scrolled.at(-1), 500);

// the waiting part is every open question, oldest first, and back from one comes to it again
await open(p, '.book-part[data-part="waiting"]');
assert.deepEqual(all(p, ".question-row").slice(1).map((r) => r.dataset["question"]), ["q1", "q2", "q3"]);
await open(p, '.waiting-list [data-question="q2"]');
assert.equal(all(p, ".book-screen").length, 0);
await retreat();
assert.equal(one(p, '.book-part[data-part="waiting"]').getAttribute("aria-pressed"), "true");

// a link to a card changes tab: Back is the page again, where it was, and then the list (SC2)
await open(p, '.book-part[data-part="journal"]');
Object.assign(window, { scrollY: 300 });
await open(p, '.book-row[data-page="j3"]');
Object.assign(window, { scrollY: 140 });
await open(p, ".goal-line");
assert.equal(all(p, ".work-page").length, 1);
scrolled.length = 0;
await retreat();
assert.equal(title(p), "The green door");
assert.equal(scrolled.at(-1), 140);
await retreat();
assert.equal(title(p), null);
assert.equal(scrolled.at(-1), 300);
