// The count on a tab that isn't open is what is new in the view there is now and hasn't been looked at, and is what the tab marks when it is opened.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { newCards } from "../../../src/reset/work/work";
import type { FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, watching, type Page } from "../page";

type View = Wire["View"];
type Card = Wire["Card"];
const base = payload<Wire["Shown"]>("thirty_cards").view;
const plain: Card = { ...base.cards[0]!, changes: [], group: "could_start" };
const news = (...changes: Card["changes"]): Partial<Card> => ({ changes, group: "changed" });
const at = (cards: Partial<Card>[], opened: View["opened"] = null): View =>
  ({ ...base, opened, queued: [], queued_on: null, ended: [], notes: [], cards: cards.map((c, i) => ({ ...plain, card: `x${i}`, name: `card ${i}`, ...c })) });
const opening: View["opened"] = { open_parts: ["mix"], open_skills: [] };
const up = (v: View): Promise<Page> => page(["thirty_cards"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), () => v); });
const send = (p: Page, view: View): void => { p.held.take({ kind: "view", view } as Wire["Shown"]); };
const tab = (p: Page, id: string): FakeEl => p.root.querySelector(`.tab[data-tab="${id}"]`)!;
const count = (p: Page, id = "work"): string => tab(p, id).querySelector(".tab-new")!.textContent;
const marked = (p: Page): string[] => p.root.querySelector(".work-page")!.querySelectorAll(".work-card.marked").map((c) => c.querySelector(".card-more")!.dataset["card"]!);
/** The whole of these cards has been on screen. */
const see = (p: Page, ...cards: string[]): void => {
  const tops = p.root.querySelectorAll(".card-tap").filter((t) => cards.includes(t.dataset["card"]!));
  assert.equal(tops.length, cards.length, "control: they are on the page");
  for (const w of watching) { const on = tops.filter((t) => w.on.has(t)); if (on.length > 0) w.sees(...on); }
};

for (const opened of [null, opening]) {
  watching.length = 0;
  let p = await up(at([{}, {}], opened));
  assert.equal(count(p), "", "control: nothing is new");
  tab(p, "town").click();
  send(p, at([{}, news("first_shown")], opened));
  assert.equal(count(p), "1 New", "counted while the tab is closed");
  send(p, at([news("need_met"), news("first_shown")], opened));
  assert.equal(count(p), "2 New");
  tab(p, "work").click();
  assert.deepEqual(marked(p).sort(), ["x0", "x1"], "what was counted is marked");
  assert.equal(count(p), "2 New");
  see(p, "x1");
  tab(p, "town").click();
  assert.equal(count(p), "1 New", "it falls by what was looked at, and by no more");
  await wait();   // the server has heard of it
  send(p, at([news("need_met"), {}], opened));
  assert.equal(count(p), "1 New");
  send(p, at([{}, {}], opened));
  assert.equal(count(p), "", "looked at on another page");
  send(p, at([{}, news("first_shown")], opened));
  assert.equal(count(p), "1 New", "new again");

  p = await up(at([{}, {}], opened));
  tab(p, "town").click();
  send(p, at([news("new_stage"), {}], opened));
  assert.equal(count(p), opened ? "" : "1 New", "in the opening the next stage of what the player did is no news");
  assert.equal(newCards(at([news("new_stage"), {}], opened)), opened ? 0 : 1, "nor on a page that came back on another tab");
}

// a look that doesn't arrive: the card is still to be looked at
watching.length = 0;
let p = await page(["thirty_cards"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), () => at([news("first_shown")])); s.look = () => Promise.reject(new Error("lost")); });
see(p, "x0");
tab(p, "town").click();
await wait();
send(p, at([news("first_shown")]));
assert.equal(count(p), "1 New");

// an answer on its way as the player looked has the view from before, and may come after the look is heard of: what was looked at isn't new again until something later says so
watching.length = 0;
const heard: (() => void)[] = [];
let arrives: (shown: Wire["Shown"]) => void = () => undefined;
p = await page(["thirty_cards"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), () => at([news("first_shown"), {}])); s.look = () => new Promise((done) => { heard.push(done); }); });
p.server.open = () => new Promise((done) => { arrives = done; });
void p.actions.open();
await wait();
see(p, "x0");
tab(p, "town").click();
assert.equal(count(p), "");
for (const answer of heard) answer();
await wait();
arrives({ kind: "view", view: at([news("first_shown"), news("need_met")]) } as Wire["Shown"]);
await wait();
assert.equal(count(p), "1 New", "only the other card");
tab(p, "work").click();
assert.deepEqual([count(p), marked(p)], ["1 New", ["x1"]]);
tab(p, "town").click();
send(p, at([news("need_met"), {}]));
assert.equal(count(p), "1 New", "later news of it is news");

// the map's tab, open once and closed again
const land = payload<Wire["Shown"]>("map/new_ground").view;
const old: View = { ...land, map: land.map.map((s) => ({ ...s, new: false })) };
p = await page(["map/new_ground"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), () => old); });
tab(p, "map").click();
tab(p, "town").click();
assert.equal(count(p, "map"), "", "control: nothing is new");
send(p, land);
assert.equal(count(p, "map"), "1 New");
tab(p, "map").click();
assert.equal(count(p, "map"), "1 New", "the sheet they were on is in front");
const sheet = p.root.querySelectorAll(".sheet-tab").find((n) => n.querySelector(".news"))!;
assert.ok(sheet, "what was counted is marked");
sheet.click();
assert.equal(count(p, "map"), "", "it falls as the sheet is looked at");
tab(p, "town").click();
assert.equal(count(p, "map"), "");
