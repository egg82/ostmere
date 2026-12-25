// Back from what a page of the Book leads to (SC2): the same page or list, where it was.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { fakeDocument, FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel).filter(seen);
const one = (p: Page, sel: string): FakeEl => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel} on screen`); return n; };
const title = (p: Page): string | null => all(p, ".leaf-title")[0]?.textContent ?? null;
const back = (p: Page): void => one(p, ".bf-bar .bf-back").click();
type Box = FakeEl & { scrollTop: number };
// what is read and the faces each scroll in themselves (a screen come back to may have new ones), and a browser has a box that was off the page back at its top
const box = (p: Page, sel: ".bf-page" | ".bf-faces"): Box => p.root.querySelector(sel) as Box;
const lose = (read: Box, faces: Box): void => { read.scrollTop = 0; faces.scrollTop = 0; };
const scrollTo = (read: Box, to: number): void => { read.scrollTop = to; read.dispatchEvent(new FakeEvent("scroll")); };
const retreat = async (): Promise<void> => { history.back(); await wait(5); };
const open = async (p: Page, sel: string): Promise<void> => { one(p, sel).click(); await wait(5); };

// the goal waits on a card of the work page
const visit = payload<Wire["Shown"]>("book/visit");
const card = visit.view.cards.find((c) => c.group !== null)!.card;
const shown: Wire["Shown"] = { ...visit, view: { ...visit.view, goal: { text: "Go there", links: [{ to: "card", id: card, words: "there" }], tallies: [] } } };
const p = await page(["book/visit", "book/visit_words"], (s) => { s.open = () => Promise.resolve(shown); });
Object.assign(window, { scrollY: 0 });
await open(p, '.tab[data-tab="book"]');

// a name in a page is a link: back returns to the page where it was, and again to the list where it was
await open(p, '.book-part[data-part="people"]');
const read = box(p, ".bf-page"), list = box(p, ".bf-faces");
list.scrollTop = 500;
await open(p, '.book-row[data-page="f_p00"]');
scrollTo(read, 120);
await open(p, ".book-line .way");
assert.equal(title(p), null);
assert.equal(all(p, ".book-screen").length, 0, "the place isn't up");
lose(read, list);
await retreat();
assert.equal(title(p), "Orla Attercliffe");
assert.equal(box(p, ".bf-page").scrollTop, 120);
await retreat();
assert.equal(title(p), null);
assert.equal(box(p, ".bf-faces").scrollTop, 500);

// the waiting part is every open question, oldest first, and back from one comes to it again
await open(p, '.book-part[data-part="waiting"]');
assert.deepEqual(all(p, ".waiting-list .question-row").map((r) => r.dataset["question"]), ["q1", "q2", "q3"]);
await open(p, '.waiting-list [data-question="q2"]');
assert.equal(all(p, ".book-screen").length, 0);
await retreat();
assert.equal(one(p, '.book-part[data-part="waiting"]').getAttribute("aria-pressed"), "true");

// a link to a card changes tab: Back is the page again, where it was, and then the list (SC2)
await open(p, '.book-part[data-part="people"]');
box(p, ".bf-faces").scrollTop = 300;
await open(p, '.book-row[data-page="f_p00"]');
scrollTo(box(p, ".bf-page"), 140);
const [left, faces] = [box(p, ".bf-page"), box(p, ".bf-faces")];
await open(p, ".goal-line");
assert.equal(all(p, ".work-page").length, 1);
lose(left, faces);
await retreat();
assert.equal(title(p), "Orla Attercliffe");
assert.equal(box(p, ".bf-page").scrollTop, 140);
await retreat();
assert.equal(title(p), null);
assert.equal(box(p, ".bf-faces").scrollTop, 300);

// by keyboard: what a press or a Back takes away leaves the keyboard on what it came from
const press = async (sel: string): Promise<void> => { one(p, sel).focus(); await open(p, sel); };
const on = (): FakeEl => fakeDocument.activeElement!;
await press('.book-part[data-part="people"]');
assert.equal(on(), one(p, '.book-part[data-part="people"]'), "the parts are made again");
await press('.book-row[data-page="f_p00"]');
assert.equal(on().textContent, title(p));
await press(".bf-bar .bf-back");
assert.equal(on(), one(p, '.book-row[data-page="f_p00"]'));
await press('.book-row[data-page="f_p00"]');
const link = one(p, ".book-line .way");
await press(".book-line .way");
assert.ok(on().classList.contains("screen-title"), "a page come to starts at its title");
await retreat();
assert.equal(on(), link);
await retreat();
assert.equal(on(), one(p, '.book-row[data-page="f_p00"]'));
await press('.book-part[data-part="waiting"]');
await press('.waiting-list [data-question="q2"]');
await retreat();
assert.equal(on(), one(p, '.waiting-list [data-question="q2"]'));
assert.ok(all(p, ".book-part .heard-only").length > 0, "a part's count is said to be of what is new");
