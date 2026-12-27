// A closed row says a round or an hour (SC23): a line with no bar says what an hour of work takes and makes, and no more stands on a
// row than it has to.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { payload } from "../../page";
import { at, price, row, up, type Card, type View } from "../tiles";

const M = 3_600_000;
const store = (name: string, have: number, cap: number): View["stores"][number] => ({
  store: name, name, at_place: null, new: false, now: { since: 0, value: have * M, rate: 0, limit: null }, cap: cap * M, fills_at: null, empties_at: null,
  sources: [], wants: [], made_by: [], split: [], held_by: [], rated: true, rounded_up: false, find: false, went_out: [], wolves: null, drains: [], rate_until: null, carted: 0,
});
const hour = (takes: Card["price"], makes: [string, number][]): Card["hour"] =>
  ({ price: takes, makes: makes.map(([name, n]) => ({ store: name, name, one: null, units: n * M })) });
const of = (id: string): Card["gives"] => [{ id, name: id }];
const line: Partial<Card> = { work: 0, queue_as: "run", upside: "Warmer.", gives: of("roots"), price: [], makes: [] };
const view = at([
  { ...line, hour: hour([price("damp", 6, 20)], [["roots", 6]]) },
  { ...line, hour: hour([price("damp", 6, 2)], [["roots", 2.0444]]) },
  { ...line, gives: of("ash"), hour: hour([], [["ash", 4]]) },
  { ...line, gives: of("roots"), hour: hour([price("damp", 0.004, 20)], [["roots", 0.004]]) },
  { ...line, gives: of("ash"), hour: hour([], []) },
  { work: 7200, price: [{ ...price("damp", 3, 20), laid_units: 3 * M }, price("roots", 1, 9)], gives: [], upside: "Warmer.", ready_at: 1e12, hour: null },
], { stores: [store("damp", 20, 90), store("roots", 4, 90), store("ash", 90, 90)] });
view.cards[0] = { ...view.cards[0]!, card: "x0" };
view.days = [];
const mine = payload<Wire["Shown"]>("thirty_cards").view.days[0]!;

const p = await up(view);
const texts = (id: string, on: string): string[] => row(p, id).querySelectorAll(on).map((n) => n.textContent);
const needs = (id: string): [string, boolean][] => row(p, id).querySelectorAll(".card-needs .card-need").map((n) => [n.textContent, n.classList.contains("short")]);

assert.deepEqual(needs("x0"), [["damp \u22126 an hour", false]]);
assert.deepEqual(texts("x0", ".card-give"), ["roots +6 an hour"]);
assert.deepEqual(needs("x1"), [["damp \u22126 an hour", true]], "red where the store is short of an hour of it");
assert.deepEqual(texts("x1", ".card-give"), ["roots +2 an hour"]);
assert.deepEqual([texts("x2", ".card-give"), texts("x2", ".card-full")], [["ash"], ["full"]], "full, and no arrow before it");
assert.deepEqual([needs("x3"), texts("x3", ".card-give")], [[], ["\u2192 roots"]], "under 0.01 an hour is left out of a closed card");

// no upside over what a row gives, and the sheet keeps it; a row that gives nothing keeps it
const upside = (id: string): boolean[] => [".card-upside", ".sheet-upside"].map((on) => row(p, id).querySelector(on)!.hidden);
assert.deepEqual([upside("x0"), upside("x5")], [[true, false], [false, false]]);
// what the job's pile holds all of has gone from the row
assert.deepEqual(needs("x5").map(([t]) => t.split(" ")[0]), ["roots"]);
// the time stands alone
const foot = row(p, "x5").querySelector(".card-foot")!.textContent;
assert.ok(foot.length > 0 && !/About|left/.test(foot), foot);

// being done: filled from end to end, with no bar and no time
const busy = await up({ ...view, days: [{ ...mine, job: "x0" }] });
const node = row(busy, "x0");
assert.ok(node.classList.contains("running"));
assert.ok(node.querySelector(".card-fill")?.classList.contains("whole"));
assert.equal(node.querySelector(".card-foot")!.textContent, "");
assert.equal(node.querySelectorAll(".card-needs .card-need").length, 1, "it still says its hour");
assert.equal(row(p, "x0").querySelector(".card-fill"), null, "control: nobody on it");

// red is for a row that nobody is doing: a filled one never has it, and one whose store has run out is filled no more
const shortOf = (n: number): View => ({ ...view, cards: [...view.cards.slice(0, 1), { ...view.cards[1]!, hour: hour([price("damp", 6, n)], [["roots", 6]]) }] });
const thin = await up({ ...shortOf(2), days: [{ ...mine, job: "x1" }] });
assert.ok(row(thin, "x1").classList.contains("running"));
assert.deepEqual(needs("x1"), [["damp \u22126 an hour", true]], "control: red while nobody is on it");
const red = (on: typeof thin): boolean[] => row(on, "x1").querySelectorAll(".card-needs .card-need").map((n) => n.classList.contains("short"));
assert.deepEqual(red(thin), [false], "no red on a filled row");
const out = await up({ ...shortOf(0), days: [{ ...mine, job: "x1" }] });
assert.ok(!row(out, "x1").classList.contains("running"), "with the store out the row is done no more");
assert.equal(row(out, "x1").querySelector(".card-fill"), null);
assert.deepEqual(red(out), [true]);

// a mix's row is being done while there is room for one of the things it makes, and the full one still says so
const both = { ...view.cards[0]!, gives: [...of("roots"), ...of("ash")], no_room: false, hour: hour([price("damp", 6, 2)], [["roots", 6], ["ash", 4]]) };
const run: View["mixes"][number] = { mix: "m1", name: "m1", retired: null, parts: [{ kind: "card", card: "x0", share: 10_000, name: "card 0", finished: false }] };
const mixed = await up({ ...view, cards: [both], mixes: [run], days: [{ ...mine, job: null, active: "m1", running: "m1" }] });
assert.ok(row(mixed, "x0").classList.contains("running"));
assert.ok(row(mixed, "x0").querySelector(".card-fill")?.classList.contains("whole"));
assert.deepEqual(row(mixed, "x0").querySelectorAll(".card-full").map((n) => n.textContent), ["full"]);
assert.deepEqual(row(mixed, "x0").querySelectorAll(".card-needs .card-need").map((n) => n.classList.contains("short")), [false]);
