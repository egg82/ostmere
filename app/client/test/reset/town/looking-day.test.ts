// A tapped person links to their page (SC60): their day, as their row on the town's page does, and only for those who have one.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const hard = payload<Wire["Shown"]>("place/hard").view;
const theirs = hard.days.slice(1).find((d) => hard.picture!.figures.some((f) => f.person === d.owner))!;
const without = hard.picture!.figures.find((f) => !hard.days.some((d) => d.owner === f.person))!;

const tap = (picture: FakeEl, person: string): void => { picture.querySelectorAll(".figure-tap").find((b) => b.dataset["person"] === person)!.click(); };
const links = (picture: FakeEl): FakeEl[] => picture.querySelectorAll(".who-card .to-person");
const up = (p: Page): boolean => p.root.querySelector(".mix-page") !== null;
const back = async (): Promise<void> => { history.back(); await wait(10); };

async function follow(p: Page, picture: FakeEl): Promise<void> {
  tap(picture, without.person);
  assert.equal(picture.querySelector(".who-card")!.hidden, false);
  assert.deepEqual(links(picture), [], "somebody with no page has no link");
  tap(picture, theirs.owner);
  assert.deepEqual(links(picture).map((l) => l.dataset["owner"]), [theirs.owner]);
  const link = links(picture)[0]!;
  assert.equal(link.querySelector(".heard-only")!.textContent, `${theirs.name}'s day`);
  assert.ok(link.querySelector(".face") && link.querySelector(".person-name"));
  p.held.take(payload<Wire["Shown"]>("place/hard"));
  assert.equal(links(picture)[0], link, "what is under a finger stays the same node");
  link.click();
  await wait(10);
  assert.ok(up(p), "the link is their day");
  await back();
  assert.ok(!up(p));
  assert.deepEqual(links(picture).map((l) => l.dataset["owner"]), [theirs.owner], "Back is the picture, with what it said");
}

// one column: the picture is on the town's page. Only the first page of a file hears Back
let p = await page(["place/hard"]);
p.root.querySelector('.tab[data-tab="town"]')!.click();
await follow(p, p.root.querySelector(".place-page > .looking")!);

// a wide page has the picture in the middle, and it leads to the same day
p = await page(["place/hard"], () => { Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => {} }) }); });
p.root.querySelector('.tab[data-tab="town"]')!.click();
const middle = p.root.querySelector(".scene-box > .looking")!;
tap(middle, theirs.owner);
links(middle)[0]!.click();
assert.ok(up(p), "from the middle too");
