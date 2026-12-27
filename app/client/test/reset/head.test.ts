// The head above every screen: the goal line (SC44), the season's card (SC45), the stores and what changes each rate (SC46).
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import { writeRate } from "../../src/reset/head/rates";
import { fakeDocument, FakeEvent, type FakeEl } from "../fake-dom";
import { changed, filesIn, page, payload, wait, type Page } from "./page";

const sized: (() => void)[] = [];
Object.assign(globalThis, { ResizeObserver: class { constructor(tell: () => void) { sized.push(tell); } observe(): void { /* the test says when */ } } });
const texts = (p: Page, s: string): string[] => p.root.querySelectorAll(s).map((n) => n.textContent);
const one = (p: Page, s: string): FakeEl => { const n = p.root.querySelector(s); assert.ok(n, s); return n; };
const tile = (p: Page, id: string): FakeEl => one(p, `.head-tile[data-card="${id}"]`);
/** The goal has less room than it needs. */
const narrow = (p: Page): void => {
  Object.assign(document, { documentElement: { style: { setProperty: () => undefined } } });
  Object.assign(one(p, ".goal-text"), { scrollWidth: 900, clientWidth: 300 }); for (const f of sized) f();
};
const view = (name: string): Wire["View"] => payload<Wire["Shown"]>(name).view;

// a goal that fits and waits on a place: one tap goes there
let p = await page(["quiet"]);
assert.equal(one(p, ".goal-text").textContent, view("quiet").goal!.text);
assert.equal(p.root.querySelectorAll(".goal-way").length, 0);
one(p, ".goal-line").click();
assert.equal(p.root.querySelectorAll(".visit-page").length, 1);

// one that doesn't fit opens in full and closes, and has its way beside it
p = await page(["head/hard"]);
narrow(p);
const line = one(p, ".goal-line");
assert.equal(line.getAttribute("aria-expanded"), "false");
line.click();
assert.ok(one(p, ".goal-bar").classList.contains("open") && line.getAttribute("aria-expanded") === "true");
line.click();
assert.ok(!one(p, ".goal-bar").classList.contains("open"));
one(p, ".goal-way").click();
// a link to a card brings its tile into view and lets it glow until the next press; the sheet stays shut
const found = p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === "c01")!;
const tileOf = found.parentElement!;
assert.equal(found.getAttribute("aria-expanded"), "false");
assert.deepEqual(tileOf.scrolls, [{ block: "center" }]);
assert.ok(tileOf.classList.contains("glow"));
line.dispatchEvent(new FakeEvent("pointerdown"));
assert.ok(!tileOf.classList.contains("glow"));

// one that fits and waits on nothing is no button, and a place named over a question is a step on from it
p = await page(["head/bare"]);
assert.equal(one(p, ".goal-line").tagName.toLowerCase(), "p");
p = await page(["questions"]);
one(p, ".question-row").click();
assert.equal(p.root.querySelectorAll(".question-screen").length, 1);
one(p, ".goal-line").click();
await wait(20);
assert.equal(p.root.querySelectorAll(".question-screen").length, 0);
one(p, ".visit-page > .foot-bar > button").click();
await wait(20);
assert.equal(p.root.querySelectorAll(".question-screen").length, 1);

// a scene has the goal alone, and it leads nowhere
p = await page(["scene_taps"]);
assert.ok(one(p, ".goal-text").textContent.length > 0 && one(p, ".head-tiles").hidden);
assert.equal(one(p, ".goal-line").tagName.toLowerCase(), "p");
const opening = page(["catching_up"]);
await wait(40);
assert.equal(fakeDocument.body.querySelectorAll(".as-it-was").length, 1);
assert.equal(fakeDocument.body.querySelector(".game")!.hidden, true, "nothing in the head is known while it catches up");
assert.equal((await opening).root.querySelector(".game")!.hidden, false);

// the season: no tile before the game shows it, nothing counting, a sign, the last day
p = await page(["head/bare"]);
assert.ok(tile(p, "season").hidden);
p = await page(["quiet"]);
assert.deepEqual(texts(p, ".season-panel > p"), ["Paint dries in half the time.", "Nothing is counting down to the next season."]);
assert.ok(one(p, ".season-panel").hidden);
tile(p, "season").click();
assert.ok(!one(p, ".season-panel").hidden);
p = await page(["head/hard"]);
assert.equal(texts(p, ".season-panel > p").at(-1), "The long wet comes next, in 4 days at most.");
assert.equal(one(p, ".tile-sign").textContent, "\u2192 The long wet\u2264 4 days");
p = await page(["head/last_day"]);
assert.equal(texts(p, ".season-panel > p").at(-1), "The long wet comes next, in a day at most.");

// the stores: one card open at a time, a group for the town and each outpost, and the store that is out soonest on the tile
p = await page(["head/hard"]);
tile(p, "season").click();
tile(p, "stores").click();
assert.ok(one(p, ".season-panel").hidden && !one(p, ".stores-panel").hidden);
assert.deepEqual(texts(p, ".store-group > .group-title"), ["Lower Example", "The mill at Farthing Bottom", "The quay"]);
assert.deepEqual(p.root.querySelectorAll(".store-group").map((g) => g.querySelectorAll(".store-row").length), [15, 4, 4]);
assert.equal(tile(p, "stores").querySelector(".tile-under")!.textContent, "red paint empty in 30 hours");
assert.equal((await page(["head/bare"])).root.querySelector('.head-tile[data-card="stores"]')!.hidden, true);

// each end a store can be at, the rows before the still ones; one that nobody has counted has no number at all
p = await page(["head/ends"]);
const rows = p.root.querySelectorAll(".store-row");
const part = (s: string): string[] => rows.flatMap((r) => r.querySelectorAll(s).map((n) => n.textContent));
assert.deepEqual(rows.map((r) => r.dataset["store"]), ["s00", "s08", "s05", "s01", "s04", "s03", "s02", "s06"]);
assert.deepEqual(part(".store-lasts"), ["empty", "No dry wood. Out: the porch lamp, the stove, and the kiln. It all lights again as soon as there's some to burn.",
  "empty in 63 days", "", "", ""]);
assert.deepEqual(part(".store-rate"), ["\u22120.5 an hour", "", "\u2212<0.01 an hour", "+1.3 an hour", "+5 an hour", "steady"]);
assert.deepEqual(part(".store-have"), ["0 / 40", "0 / 40", "6 / 40", "40 / 40", "1204", "9 / 40", "7 / 40", "Not counted yet"]);
assert.ok(rows.slice(6).every((r) => r.querySelector("button") === null), "a still store is no button");

// the whole row is the one button, and what it opens to stays open under a press
const [row] = rows as [(typeof rows)[number]];
const shut = (): boolean => row.querySelector(".rate-list")?.hidden ?? true;
assert.equal(row.querySelectorAll("button").length, 1);
assert.ok(shut());
row.querySelector(".store-name")!.click();
assert.ok(!shut(), "a tap on the name opens it");
row.querySelector(".rate-list")!.click();
assert.ok(!shut(), "a tap in what it opened leaves it open");
row.querySelector(".store-rate")!.click();
assert.ok(shut(), "a tap on the rate shuts it once");
rows[7]!.querySelector(".store-name")!.click();
assert.equal(rows[7]!.querySelector(".rate-list"), null, "a store nobody has counted opens nothing");

// a full store that a mix still goes into is on the closed tile, though its rate is nought; one that nothing feeds isn't
const under = async (fed: boolean): Promise<string | undefined> => {
  const shown = payload<Wire["Shown"]>("head/ends");
  const full = shown.view.stores[1]!;
  shown.view.stores = [{ ...full, now: { ...full.now!, rate: 0 } }];
  shown.view.days = [{ owner: "o", name: "O", is_crew: false, stands_idle: false, person: null, active: null, running: null, job: null, job_parts: [], line_waits: [], claims: [], crew_has: null, mix_has: null, job_has: null, rules: [], passed: [], jobs_over: [], rule_on: null, holding: [], and_waits: [], may_add: [], doing: null, full: fed ? [{ card: "c", store: full.store, name: "C", one: null, wasted: 1 }] : [] }];
  const q = await page(["head/ends"], (s) => { s.open = () => Promise.resolve(shown); });
  return tile(q, "stores").querySelector(".tile-under")?.textContent;
};
assert.equal(await under(true), `${view("head/ends").stores[1]!.name} full`);
assert.equal(await under(false), "", "a full store nothing goes into is no news");

// what the named rows don't account for is a row with its figure and no name
p = await page(["head/hard"]);
tile(p, "stores").click();
const opened = p.root.querySelector('.stores-panel .store-row[data-store="s03"]')!;
opened.querySelector(".store-top")!.click();
const list = opened.querySelectorAll(".rate-source");
assert.equal(list.length, 6);
assert.equal(list[5]!.textContent, `Other changes ${list[5]!.querySelector(".source-rate")!.textContent}`);

// a rate has one place, two only where one would read 0.0, and a whole one none; under 0.01 it reads "<0.01" (676)
assert.deepEqual([-5645, 5030, 1740, -25, 30, -96, 5000, 4, 0].map(writeRate), ["\u22125.6", "+5", "+1.7", "\u22120.03", "+0.03", "\u22120.1", "+5", "+<0.01", "0"]);

// in every payload, every rate is written so
const names = filesIn("fixtures/reset", ".json").map((f) => f.slice(0, -5));
let checked = 0;
for (const name of names) {
  const sent = payload<Wire["Shown"]>(name) as { view?: Wire["View"] | null };
  for (const s of sent.view?.stores ?? []) {
    for (const rate of [...(s.now ? [s.now.rate] : []), ...s.sources.map((x) => x.rate)]) {
      assert.ok(/^[+\u2212]?(\d+(\.[1-9])?|0\.0[1-9]|<0\.01)$/.test(writeRate(rate)), `${name}: ${s.name}`);
      checked += 1;
    }
  }
}
assert.ok(names.length > 25 && checked > 150, `${names.length} payloads, ${checked} stores`);

// the player's own needs that are on: a chip each, in the order sent, its word over what it costs, and a tone for its shape
const felt = (q: Page): string[][] => q.root.querySelectorAll(".chip").map((c) => [c.dataset["tone"]!, ...c.querySelectorAll("span").map((s) => s.textContent)]);
const sent = view("first_day").felt.map((f) => [f.tone, f.name, f.costs_now]);
assert.equal(sent.length, 3);
p = await page(["first_day"], (server) => {
  const open = server.open, act = server.act;
  let off = false;
  const fewer = <T extends object>(got: T): T => (off ? changed(got, (v) => ({ ...v, felt: v.felt.slice(1).reverse() })) : got);
  server.act = async (request) => { off = true; return fewer(await act(request)); };
  server.open = async () => fewer(await open());
});
assert.deepEqual(felt(p), sent);
assert.ok(!one(p, ".felt").hidden && p.root.querySelectorAll(".felt button").length === 0, "a chip is a state, not a control");
// one goes off, and the two left come the other way round
p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === "c01")!.click();
one(p, ".card-start > button").click();
await wait(80);
assert.deepEqual(felt(p), sent.slice(1).reverse());
p = await page(["quiet"]);
assert.equal(p.root.querySelectorAll(".chip").length, 0);
assert.ok(one(p, ".felt").hidden, "none on draws no row");
p = await page(["scene_taps"], (server) => {
  const open = server.open;
  server.open = async () => changed(await open(), (v) => ({ ...v, felt: view("first_day").felt }));
});
assert.ok(one(p, ".felt").hidden, "a scene has the goal alone");

// under a cost, the line that says a store is out leads to what gives some of it, and with nowhere to go is only said
const out = async (leads: { to: "card"; id: string } | null): Promise<Page> => page(["first_day"], (s) => {
  const open = s.open;
  s.open = async () => changed(await open(), (v) => ({ ...v, felt: v.felt.map((f, i) => (i ? f : { ...f, need_out: { text: "Out of it", leads } })) }));
});
p = await out({ to: "card", id: view("first_day").cards.find((c) => c.group !== null)!.card });
assert.deepEqual(texts(p, ".chip-out"), ["Out of it"]);
p.root.querySelectorAll(".tab").find((t) => t.dataset["tab"] === "town")!.click();
one(p, "button.chip-out").click();
assert.equal(p.root.querySelectorAll(".tab").find((t) => t.getAttribute("aria-current") === "page")!.dataset["tab"], "work");
p = await out(null);
assert.deepEqual([texts(p, ".chip-out"), p.root.querySelectorAll(".felt button").length], [["Out of it"], 0]);

// a goal that leads to a tab turns to it, and one that leads to what isn't on screen is no button (SC44)
const led = async (id: string): Promise<Page> => page(["quiet"], (s) => {
  const open = s.open;
  s.open = async () => changed(await open(), (v) => ({ ...v, goal: { ...v.goal!, leads: { to: "tab", id } } }));
});
p = await led(view("quiet").screens.at(-1)!.screen);
assert.equal(one(p, ".goal-line").tagName.toLowerCase(), "button");
assert.ok(one(p, ".goal-line").classList.contains("goes"));
one(p, ".goal-line").click();
p = await led("no_such_tab");
assert.equal(one(p, ".goal-line").tagName.toLowerCase(), "p");
