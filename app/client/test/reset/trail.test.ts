// A link that leads to a card on the work page, and Back from it (SC2): the page that was up, as far down as it was.
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import { fakeDocument, type FakeEl } from "../fake-dom";
import { page, payload, wait, type Page } from "./page";

type Shown = Wire["Shown"];
const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel).filter(seen);
const one = (p: Page, sel: string): FakeEl => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel} on screen`); return n; };
const scroll = (y?: number): number => {
  if (y !== undefined) Object.assign(window, { scrollY: y });
  return window.scrollY;
};
const phoneBack = async (): Promise<void> => { history.back(); await wait(10); };
const button = async (p: Page): Promise<void> => { one(p, ".trail-bar > button").click(); await wait(10); };
const upTab = (p: Page): string | undefined => all(p, ".tab").find((t) => t.getAttribute("aria-current") === "page")?.dataset["tab"];

// the goal waits on a card of the work page, and is above every tab, a place's page and a question
const hard = payload<Shown>("place/hard");
const id = hard.view.cards.find((c) => c.group !== null)!.card;
const view: Shown = { ...hard, view: { ...hard.view, goal: { text: "Go there", leads: { to: "card", id }, tallies: [] }, questions: [...hard.view.questions, { ...hard.view.questions[0]!, question: "q9" }] } };
const p = await page(["place/hard"], (s) => { s.open = () => Promise.resolve(view); });
Object.assign(window, { scrollTo: (_x: number, y: number) => { scroll(y); } });
const go = async (): Promise<void> => { one(p, ".goal-line").click(); await wait(10); };

assert.equal(upTab(p), "work");
await go();
assert.equal(all(p, ".trail-bar").length, 0, "a link on the card's own page has nothing to go back over");

// from another tab: either Back is that tab, as far down
one(p, '.tab[data-tab="town"]').click();
for (const back of [phoneBack, () => button(p)]) {
  scroll(340);
  await go();
  assert.equal(upTab(p), "work");
  scroll(10);
  await back();
  assert.equal(upTab(p), "town");
  assert.equal(scroll(), 340);
  assert.equal(all(p, ".trail-bar").length, 0);
}

// from a place's page over that tab: the place again, then the tab under it, each where it was
one(p, '.tab[data-tab="work"]').click();
scroll(60);
one(p, ".to-place").click();
await wait(10);
const title = (): string => one(p, ".visit-page .screen-title").textContent.replace(/ New$/, "");
const place = title();
scroll(220);
await go();
scroll(15);
assert.equal(all(p, ".visit-page").length, 0);
await button(p);
assert.equal(title(), place);
assert.equal(scroll(), 220);
await phoneBack();
assert.equal(all(p, ".visit-page").length, 0);
assert.equal(upTab(p), "work");
assert.equal(scroll(), 60);

// a tab the player picks themselves lets the way back go
one(p, '.tab[data-tab="town"]').click();
await go();
one(p, '.tab[data-tab="map"]').click();
await wait(10);
assert.equal(all(p, ".trail-bar").length, 0);

// from the mixes day over the work page: the day again
one(p, '.tab[data-tab="work"]').click();
scroll(80);
one(p, ".th-edit").click();
await wait(10);
assert.equal(all(p, ".work-page").length, 0);
scroll(130);
await go();
assert.equal(all(p, ".work-page").length, 1);
await button(p);
assert.equal(all(p, ".work-page").length, 0, "the day is up again");
assert.equal(scroll(), 130);
await phoneBack();
assert.equal(all(p, ".work-page").length, 1);

// from a question: the question again, and then what it was opened over
scroll(90);
one(p, ".newest .question-row").click();
await wait(10);
scroll(260);
await go();
scroll(15);   // wherever the card is
assert.equal(all(p, ".question-screen").length, 0);
await button(p);
assert.equal(all(p, ".question-screen").length, 1);
assert.equal(scroll(), 260);
await phoneBack();
assert.equal(all(p, ".question-screen").length, 0);
assert.equal(scroll(), 90);

// from the waiting list: the list again
one(p, ".all-waiting").click();
await wait(10);
scroll(70);
await go();
await button(p);
assert.equal(all(p, ".waiting-screen").length, 1);
assert.equal(scroll(), 70);

// by keyboard, the goal's button is made again: Back puts the keyboard at the page's title
await phoneBack();
one(p, '.tab[data-tab="town"]').click();
const link = one(p, ".goal-line");
link.focus();
await go();
link.remove();
const bar = one(p, ".trail-bar > button");
bar.focus();
await button(p);
assert.ok(fakeDocument.activeElement!.classList.contains("screen-title"), "the keyboard is nowhere");

// by keyboard, a question answered and gone: the keyboard goes to the row that stands in its place (SC69)
one(p, '.tab[data-tab="work"]').click();
const rest: Shown = { ...view, view: { ...view.view, at: view.view.at + 1, questions: view.view.questions.slice(0, -1) } };
p.server.act = () => { p.server.open = () => Promise.resolve(rest); return Promise.resolve({ kind: "view", view: rest.view } as Shown); };
const asked = one(p, ".newest .question-row");
asked.focus();
asked.click();
await wait(10);
one(p, ".question-screen .pick").click();
one(p, ".question-screen .main-button").focus();
one(p, ".question-screen .main-button").click();
await wait(20);
assert.equal(all(p, ".question-screen").length, 0);
assert.ok(all(p, ".question-row").includes(fakeDocument.activeElement!), "the keyboard is nowhere after an answer");
