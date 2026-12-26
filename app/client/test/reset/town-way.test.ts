// Whatever leads to the town's page goes to the Town tab (764), never as a visit over the tab that is up, and Back is where
// the player was. Another place's page stays a visit.
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import type { FakeEl } from "../fake-dom";
import { page, payload, wait, type Page } from "./page";

type Shown = Wire["Shown"];
const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel).filter(seen);
const one = (p: Page, sel: string): FakeEl => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel} on screen`); return n; };
const upTab = (p: Page): string | undefined => all(p, ".tab").find((t) => t.getAttribute("aria-current") === "page")?.dataset["tab"];
const scroll = (y?: number): number => {
  if (y !== undefined) Object.assign(window, { scrollY: y });
  return window.scrollY;
};
const tap = async (p: Page, sel: string): Promise<void> => { one(p, sel).click(); await wait(10); };

const hard = payload<Shown>("place/hard");
const job = hard.view.cards.find((c) => c.at_place?.id === "town")!;   // made a standing job that the town's page lists
const q = hard.view.questions[0]!;
const sheets = payload<Shown>("map/one").view.map;   // with the town's mark on it
const view: Shown = { ...hard, view: { ...hard.view,
  map: sheets,
  cards: hard.view.cards.map((c) => (c === job ? { ...c, group: null, most: 1 } : c)),
  goal: { text: "Go there", leads: { to: "place", id: "town" }, tallies: [] },
  questions: [{ ...q, links: [{ to: "place", id: "town", words: q.paragraphs[0]! }] }] } };
const p = await page(["place/hard"], (s) => { s.open = () => Promise.resolve(view); });
Object.assign(window, { scrollTo: (_x: number, y: number) => { scroll(y); } });

/** The tab is Town's own page, with its people to tap, and nothing is over a tab. */
function onTown(from: string): void {
  assert.equal(upTab(p), "town", `from ${from}`);
  assert.equal(all(p, ".visit-page").length, 0, `a visit from ${from}`);
  assert.ok(all(p, ".place-page .townsfolk").length > 0, `no townsfolk from ${from}`);
}
let work: FakeEl;

// work.ts: the row on Tasks comes to the town's work, and either Back is Tasks as far down
const row = (): FakeEl => all(p, ".to-place").find((n) => n.textContent.includes(job.at_place!.name))!;
for (const back of [async () => { history.back(); await wait(10); }, () => tap(p, ".trail-bar > button")]) {
  scroll(340);
  row().click();
  await wait(10);
  onTown("the row on Tasks");
  work = one(p, ".place-part.work_here");
  assert.deepEqual(work.scrolls.at(-1), { block: "start" });
  await back();
  assert.equal(upTab(p), "work");
  assert.equal(scroll(), 340);
  assert.equal(all(p, ".trail-bar").length, 0);
}

// talk/leads.ts: the goal's line, and a name in a question, which Back comes to again
const asked = work!.scrolls.length;
await tap(p, ".goal-line");
onTown("the goal");
assert.equal(work!.scrolls.length, asked, "any other link opens the page at its top");
await tap(p, ".trail-bar > button");
await tap(p, ".newest .question-row");
await tap(p, ".question-screen .way");
onTown("a question");
await tap(p, ".trail-bar > button");
assert.equal(all(p, ".question-screen").length, 1);
history.back();
await wait(10);

// places/list.ts and places/map.ts: the map's row and its mark
for (const from of [`.place-row[data-place="town"]`, `.map-name[data-place="town"]`]) {
  await tap(p, `.tab[data-tab="map"]`);
  await tap(p, from);
  onTown(from);
  await tap(p, ".trail-bar > button");
  assert.equal(upTab(p), "map", from);
  assert.equal(all(p, ".places-tab .townsfolk").length, 0, "the town's page doesn't stand under the list");
}

// another place is still a visit over the tab it was opened from
await tap(p, `.place-row[data-place="l1"]`);
assert.equal(all(p, ".visit-page").length, 1);
history.back();
await wait(10);
assert.equal(upTab(p), "map", "a visit goes back to the tab under it");
