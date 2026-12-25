// A tapped person links to their page in the Book (SC60), whether or not they have a day; the link, the tab's mark and a link to
// an answer that can still be changed (SC20) open a page the same way; Back is the picture as it was.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const hard = payload<Wire["Shown"]>("place/hard").view;
const words = payload<Wire["BookShown"]>("book/visit_words");
const changed = hard.changeable.find((c) => c.person !== null)!;
const theirs = hard.people.find((p) => !hard.days.some((d) => d.owner === p.person))!.person;
const unmet = hard.picture!.figures.find((f) => !hard.book.person_ids.includes(f.person))!.person;
const nameOf = (id: string): string => hard.people.find((p) => p.person === id)!.name;
assert.ok(hard.book.person_ids.includes(theirs), "somebody with a page and no day");
// a line of a journal page names the question whose answer can be changed
const asked = structuredClone(words);
asked.chapters.find((c) => c.part === "journal")!.pages.find((g) => g.page === "j2")!.lines[0]!.links = [{ to: "question", id: changed.question, words: "Nothing" }];

const tap = (picture: FakeEl, person: string): void => { picture.querySelectorAll(".figure-tap").find((b) => b.dataset["person"] === person)!.click(); };
const links = (picture: FakeEl): FakeEl[] => picture.querySelectorAll(".who-card .to-person");
const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel).filter(seen);
const one = (p: Page, sel: string): FakeEl => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel} on screen`); return n; };
const title = (p: Page): string | null => all(p, ".leaf-title")[0]?.textContent ?? null;
const open = async (p: Page, sel: string): Promise<void> => { one(p, sel).click(); await wait(10); };
const back = async (): Promise<void> => { history.back(); await wait(10); };

async function start(wide = false): Promise<Page> {
  const p = await page(["place/hard", "book/visit_words"], (s) => { s.book = () => Promise.resolve(asked); },);
  if (wide) Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => {} }) });
  return p;
}

async function follow(p: Page, find: () => FakeEl): Promise<void> {
  tap(find(), unmet);
  assert.equal(find().querySelector(".who-card")!.hidden, false);
  assert.deepEqual(links(find()), [], "somebody with no page has no link");
  tap(find(), theirs);
  assert.deepEqual(links(find()).map((l) => l.dataset["person"]), [theirs], "no day is needed");
  const link = links(find())[0]!;
  assert.ok(link.querySelector(".face") && link.querySelector(".person-name"));
  p.held.take(payload<Wire["Shown"]>("place/hard"));
  assert.equal(links(find())[0], link, "what is under a finger stays the same node");
  link.click();
  await wait(10);
  assert.equal(title(p), nameOf(theirs), "the link is their page");
  await back();
  assert.equal(title(p), null, "one Back");
  assert.deepEqual(links(find()).map((l) => l.dataset["person"]), [theirs], "Back is the picture, with what it said");
}

// one column: the picture is on the town's page. Only the first page of a file hears Back
const p = await start();
await open(p, '.tab[data-tab="town"]');
await follow(p, () => one(p, ".place-page > .looking"));
assert.equal(all(p, ".book-screen").length, 0, "the town is up again");

// the Back under the page is the same step, and the only one
tap(one(p, ".place-page > .looking"), theirs);
links(one(p, ".place-page > .looking"))[0]!.click();
await wait(10);
assert.equal(all(p, ".book-bar .quiet-button").length, 0, "one Back");
await open(p, ".trail-bar .quiet-button");
assert.equal(all(p, ".place-page > .looking").length, 1);

// on a place's own page, too
await open(p, '.tab[data-tab="map"]');
await open(p, '.place-row[data-place="l1"], .map-screen [data-place="l1"]');
await follow(p, () => one(p, ".visit-page .looking"));
await back();

// the mark: the first new page, with no step back to anything
await open(p, '.tab[data-tab="book"]');
assert.equal(title(p), "The green door");
assert.equal(all(p, ".trail-bar .quiet-button").length, 0);

// an answer that can be changed, named in a page of the Book: the person's page, with it, and Back is the page it was named on
await open(p, '.book-part[data-part="journal"]');
while (!all(p, ".book-line .way").some((w) => w.textContent === "Nothing")) await open(p, ".book-bar .quiet-button");
const from = title(p);
all(p, ".book-line .way").find((w) => w.textContent === "Nothing")!.click();
await wait(10);
assert.equal(title(p), nameOf(changed.person!));
assert.equal(all(p, ".book-leaf .changeable").length, 1);
await back();
assert.equal(title(p), from);
