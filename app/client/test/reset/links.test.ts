// A name that has a page is to tap and Back is where the player was, at the same scroll (SC2); what is reported of it is ids (SC4).
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import type { FakeEl } from "../fake-dom";
import { openSheetOf, page, payload, wait, type Page } from "./page";

type Shown = Wire["Shown"];
const hard = payload<Shown>("place/hard");

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => { const n = p.root.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const named = (p: Page, sel: string, words: string): FakeEl => { const n = all(p, `${sel} .way`).find((w) => w.textContent === words); assert.ok(n, `${words} is no link in ${sel}`); return n; };
const title = (p: Page): string => one(p, ".visit-page .screen-title").textContent.replace(/ New$/, "");
const placeName = (id: string): string => hard.view.places.find((x) => x.place === id)!.name;
const person = (id: string): string => hard.view.people.find((x) => x.person === id)!.name;
const card = (p: Page, id: string): FakeEl => all(p, ".card-more").find((c) => c.dataset["card"] === id)!.parentElement!;
const head = (p: Page, id: string): FakeEl => card(p, id).querySelector(".card-more")!;
const scroll = (y?: number): number => {
  if (y !== undefined) Object.assign(window, { scrollY: y });
  return window.scrollY;
};
const open = async (names: string[], change: Shown = hard): Promise<Page> => {
  const p = await page(names, (s) => { s.open = () => Promise.resolve(change); });
  Object.assign(window, { scrollTo: (_x: number, y: number) => { scroll(y); } });
  return p;
};
const phoneBack = async (): Promise<void> => { history.back(); await wait(10); };
const button = async (p: Page): Promise<void> => { one(p, ".visit-page > .foot-bar > button").click(); await wait(10); };

// a name on an open card, and one in its words
const c03 = hard.view.cards.find((c) => c.card === "c03")!;
const worded: Shown = {
  ...hard, view: {
    ...hard.view,
    cards: hard.view.cards.map((c) => (c.card === "c03" ? { ...c, paragraphs: ["Ask at the quay first."], links: [{ to: "place" as const, id: "l2", words: "the quay" }] } : c)),
  },
};
const reported: [string, Record<string, unknown>][] = [];

// only the first page of a file hears the phone's Back: everything that goes back is on this one
let p = await open(["place/hard"], worded);
Object.assign(window, { umami: { track: (name: string, data: Record<string, unknown>) => { reported.push([name, data]); } } });

// the card's place: the page of it, at its top; either Back is the card still open, as far down as it was
for (const back of [phoneBack, () => button(p)]) {
  head(p, "c03").click();
  scroll(300);
  const sheet = openSheetOf(p);
  assert.equal(sheet.open, true);
  named(p, ".sheet-at", placeName("l1")).click();
  await wait(10);
  assert.equal(title(p), placeName("l1"));
  assert.equal(sheet.open, false, "the sheet isn't left over the page the name leads to");
  assert.equal(scroll(), 0);
  const there = one(p, '.visit-page .card-more[data-card="c03"]');   // its tile and its sheet on the place's own page
  there.click();
  assert.equal(all(p, ".visit-page .card-place .way").length + openSheetOf(p).querySelectorAll(".sheet-at .way").length, 0, "a place's own page doesn't lead to itself");
  openSheetOf(p).querySelector(".sheet-actions button")!.click();
  await wait(10);
  await back();
  assert.equal(all(p, ".visit-page").length, 0);
  assert.equal(head(p, "c03").getAttribute("aria-expanded"), "false", "Back doesn't open the sheet again");
  assert.equal(scroll(), 300);
}

// a word in the card, and a person on it
head(p, "c03").click();
named(p, ".card-words", "the quay").click();
assert.equal(title(p), placeName("l2"));
await button(p);
head(p, "c03").click();
named(p, ".on-it", person(c03.out[0]!.id)).click();
await wait(10);   // the sheet's own history step lands before the next Back
assert.equal(title(p), placeName("l1"), "a person's name is the page of where they are");
await phoneBack();

// a store in a price: the stores open at it, and Back folds them and goes back down
const stores = (): FakeEl => all(p, ".head-tile").find((t) => t.dataset["card"] === "stores")!;
const price = c03.price[0]!;
for (const back of [phoneBack, async (): Promise<void> => { one(p, ".head-back").click(); await wait(10); }]) {
  head(p, "c03").click();
  scroll(200);
  named(p, ".price-name", price.name).click();
  await wait(10);   // the sheet's own history step lands before the next Back
  assert.equal(stores().getAttribute("aria-expanded"), "true");
  assert.equal(one(p, ".head-back").hidden, false);
  scroll(20);
  await back();
  assert.equal(stores().getAttribute("aria-expanded"), "false");
  assert.equal(one(p, ".head-back").hidden, true);
  assert.equal(scroll(), 200);
}

// stores opened by their tile go back nowhere
stores().click();
assert.equal(one(p, ".head-back").hidden, true);
stores().click();
await wait(10);

// a question: the asker and a place in its words; a change opened from that place, and each step back in turn
const q1 = hard.view.questions[0]!, l1 = q1.links[0]!;
assert.equal(all(p, ".question-row .way").length, 0, "a row that is itself to tap has no link in it");
scroll(150);
head(p, "c03").click();
named(p, ".sheet-at", placeName("l1")).click();
await wait(10);
one(p, ".visit-page .changeable .quiet-button").click();
await wait(10);
assert.equal(all(p, ".question-screen").length, 1);
await phoneBack();
assert.equal(title(p), placeName("l1"), "back from a question opened on a place is the place");
await phoneBack();
assert.equal(head(p, "c03").getAttribute("aria-expanded"), "false", "Back doesn't open the sheet again");
assert.equal(scroll(), 150);

one(p, ".question-row").click();
await wait(10);
one(p, ".question-screen [data-answer]").click();
named(p, ".asks", person(q1.asks[0]!.id)).click();
assert.equal(all(p, ".place-page > .screen-title")[0]!.textContent.replace(/ New$/, ""), placeName("town"), "the town's is the Town tab");
one(p, ".trail-bar > button").click();
await wait(10);
one(p, ".question-screen [data-answer]").click();   // made again, as after any link to a tab
named(p, ".question-text", l1.words).click();
assert.equal(title(p), placeName("l1"));
one(p, ".visit-page .changeable .quiet-button").click();
await wait(10);
await phoneBack();
assert.equal(title(p), placeName("l1"));
await phoneBack();
assert.equal(one(p, ".question-screen .question-text").textContent.includes(q1.paragraphs[0]!), true, "the question it was asked over");
assert.equal(one(p, ".question-screen").classList.contains("picked"), true, "with the answer still picked");
await phoneBack();
assert.equal(all(p, ".question-screen").length, 0);
assert.equal(scroll(), 150);

// what is reported: which screen and from which, as ids
const seen = reported.filter(([name]) => name === "screen").map(([, data]) => data);
assert.ok(seen.length > 10);
for (const data of seen) {
  assert.deepEqual(Object.keys(data).sort(), ["from", "screen"]);
  for (const id of Object.values(data)) assert.ok(/^[a-z]+([/_][a-z0-9_]+)*$/.test(String(id)), String(id));
}
assert.ok(seen.some((d) => d["screen"] === "place/l1" && d["from"] === "work"));
assert.ok(seen.some((d) => d["screen"] === "work" && d["from"] === "place/l1"));
assert.ok(seen.some((d) => d["screen"] === "stores" && d["from"] === "work"));
assert.ok(seen.some((d) => d["screen"] === `question/${q1.question}` && d["from"] === "work"));

// a name with no page is plain words
const bare: Shown = { ...worded, view: { ...worded.view, places: worded.view.places.filter((x) => x.place === "town") } };
p = await open(["place/hard"], bare);
head(p, "c03").click();
const words = openSheetOf(p).textContent;
assert.ok(words.includes(placeName("l1")) && words.includes("Ask at the quay first."));
for (const there of [card(p, "c03"), openSheetOf(p)]) assert.equal(there.querySelectorAll(".card-place .way, .sheet-at .way, .card-words .way, .on-it .way").length, 0);
head(p, "c01").click();
assert.equal(openSheetOf(p).querySelectorAll(".sheet-at .way").length, 1, "control: the town has a page");
