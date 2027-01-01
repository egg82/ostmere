// One of a thing is worded as one, on every line that puts a number before a thing's name, by the number as it is shown.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { givenNode } from "../../../src/reset/questions/given";
import { takes } from "../../../src/reset/questions/says";
import type { ScreenContext } from "../../../src/reset/shell/screen";
import { wordIn } from "../../../src/reset/shell/words";
import { amount, needed, priceText, wastedText } from "../../../src/reset/work/facts";
import type { FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";

const Q = 3_600_000;
const thing = (units: number): Wire["Amount"] => ({ store: "s01", name: "pegs", one: "peg", units });
const price = (need_units: number): Wire["Price"] => ({ store: "s01", name: "pegs", one: "peg", need_units, have_units: 0, laid_units: 0, gathering: null });
const texts = (p: Page, selector: string): string[] => p.root.querySelectorAll(selector).map((n: FakeEl) => n.textContent);
/** The page whose first view has been changed. */
const opened = (names: string[], change: (view: Wire["View"]) => Wire["View"]): Promise<Page> =>
  page(names, (server) => { const open = server.open; server.open = async () => changed(await open(), change); });
const moved = async (...amounts: Wire["Amount"][]): Promise<string[]> => {
  const p = await opened(["scene_45_lines"], (v) => ({ ...v, scene: { ...v.scene!, moved: amounts } }));
  while (p.lines().length < 45) { if (p.lines().length === 6) p.root.querySelector(".tap-mark")!.click(); else p.root.querySelector(".saying")!.click(); }
  return texts(p, ".moved > li");
};

// the search's line: 1, 3, what is held rounded down, what is taken rounded up, and a thing with no word for one
assert.deepEqual(await moved(thing(Q), thing(3 * Q), thing(1.5 * Q), thing(-0.5 * Q), thing(-2 * Q), { ...thing(Q), one: null }), [
  "Into the stores: 1 peg", "Into the stores: 3 pegs", "Into the stores: 1 peg", "Out of the stores: 1 peg", "Out of the stores: 2 pegs", "Into the stores: 1 pegs",
]);

// a card's price, a stage's, a guard's cost
assert.deepEqual([amount(thing(Q)), amount(thing(1.5 * Q)), priceText([thing(Q), thing(3 * Q)])], ["1 peg", "2 pegs", "1 peg, 3 pegs"]);
assert.equal(priceText(needed({ ...payload<Wire["Shown"]>("scene_taps").view.cards[0]!, price: [price(Q)] })), "1 peg");

// a question's cost, and what the answer just given took
const asked = payload<Wire["Shown"]>("questions").view.questions[0]!.answers[0]!;
const answer: Wire["Answer"] = { ...asked, cost: [price(Q), price(3 * Q)], cost_work: 0, work_name: null, work_one: null };
assert.deepEqual(takes(answer), ["1 peg", "3 pegs"]);
// the work it costs, by the number as it is printed, which rounds up to a whole hour
const work = (cost_work: number): string[] => takes({ ...answer, cost: [], cost_work, work_name: "hours of work", work_one: "hour of work" });
assert.deepEqual([3600, 3599, 3601, 10800].flatMap(work), ["1 hour of work", "1 hour of work", "2 hours of work", "3 hours of work"]);
const words = payload<Wire["Shown"]>("scene_taps").view;
const ctx = { word: (w: Parameters<typeof wordIn>[1], fills?: Record<string, string>) => wordIn(words, w, fills), asking: { gone: false, given: answer } } as ScreenContext;
assert.deepEqual(Array.from(givenNode(ctx)[0]!.querySelectorAll("p"), (n) => n.textContent), ["Out of the stores: 1 peg", "Out of the stores: 3 pegs"]);

// a full store's waste, by the rate as it is shown
assert.equal(wastedText(ctx, { card: "c01", store: "s01", name: "pegs", one: "peg", wasted: Q / 3600 }), wordIn(words, "wasted", { n: "1", item: "peg" }));

// what a raid would take, and a guard's cost, on a road's page
const road = await opened(["map/road"], (v) => ({ ...v, roads: v.roads.map((r) => ({ ...r, loses: r.loses.map(() => thing(Q)), guards: r.guards.map((g) => ({ ...g, costs: g.costs && [thing(Q)] })) })) }));
road.root.querySelectorAll(".tab").find((t) => t.dataset["tab"] === "map")!.click();
await wait();
road.root.querySelector('.road-row[data-road="r1"]')!.click();
await wait();
assert.deepEqual(texts(road, ".raid-takes"), ["It would take 1 peg.", "It would take 1 peg."]);
assert.deepEqual(texts(road, ".guard-cost").map((t) => t.endsWith("1 peg")), [true, true, true]);
