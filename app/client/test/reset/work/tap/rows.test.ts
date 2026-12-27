// A card is a row (SC23) and a button: raised where a tap starts it, filled by the mix; a tap on the row a tap is running, or on a
// flat one, opens it. Under its name stand what it needs, what it gives and its upside.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { payload, wait, type Page } from "../../page";
import { at, price, row, send, sheet, tap, up, type Card, type View } from "../tiles";

const UNIT = 3_600_000;
const store = (name: string, have: number): View["stores"][number] => ({
  store: name, name, at_place: null, new: false, now: { since: 0, value: have * UNIT, rate: 0, limit: null }, cap: 18 * UNIT, fills_at: null, empties_at: null,
  sources: [], made_by: [], split: [], rated: true, rounded_up: false, find: false, went_out: [], wants: [], untimed: false, wolves: null, carted: 0,
});
const press = (p: Page, id: string) => row(p, id).querySelector(".card-tap")!;
const raised = (p: Page, id: string): boolean => row(p, id).classList.contains("ready");
const open = (p: Page, id: string): string | null => row(p, id).querySelector(".card-more")!.getAttribute("aria-expanded");

// raised, filled by a tap, flat: a tap on either of the other two opens it, as its dots do
const busy = { group: "under_way", ready_at: 9e9, one_tap: null } as const;
const view = at([{}, busy, { price: [price("roots", 3, 0)], one_tap: null }]);
let p = await up(view);
assert.deepEqual(["x0", "x1", "x2"].map((id) => raised(p, id)), [true, false, false]);
const asked = p.server.asked.length;
for (const id of ["x1", "x2"]) {
  await tap(p, id);
  assert.equal(open(p, id), "true", `${id}: a press opens it`);
  sheet(p, id).close();
}
assert.equal(p.server.asked.length, asked);
assert.equal(row(p, "x1").querySelector(".card-more")!.hidden, false);
await tap(p, "x1", ".card-more");
assert.equal(open(p, "x1"), "true", "a filled row's dots are a button");
// the same node all along, as a tap on it starts to start it and stops
const node = press(p, "x0");
send(p, at([busy, {}, {}]));
assert.equal(press(p, "x0"), node);
assert.deepEqual([raised(p, "x0"), raised(p, "x1")], [false, true]);

// a job the mix has the hands on is filled: a press takes the player's own hands to it. Not the one a tap runs, nor
// one that a tap can't take.
const mixed = { queue_as: "run", one_tap: null, group: "under_way", ready_at: 9e9 } as const;
const tapped: View["queued"] = [{ kind: "run", times: 1, before_rules: false, after: null, card: "x1", name: "card 1", work: 5, done_work: 0, held: null, lacks: [] }];
p = await up(at([mixed, { ...mixed, one_tap: "start" }, { ...mixed, blocked: { reason: null, unmet: ["Stairs 2"], halves: [], short: [], waits_for: [], unfelt: null } }], { queued: tapped, queued_on: 0 }));
assert.deepEqual([0, 1, 2].map((i) => [row(p, `x${i}`).classList.contains("running"), raised(p, `x${i}`)]), [[true, true], [true, false], [true, false]]);
assert.equal(press(p, "x0").getAttribute("aria-label"), null, "named as any other card");
await tap(p, "x0");
assert.deepEqual(p.server.asked.at(-1)!.action, { kind: "set_queue", queue: [{ kind: "run", times: 1, before_rules: false, card: "x0" }, { kind: "run", times: 1, before_rules: false, card: "x1" }], tapped: true });

// a job of the running mix that waits is flat as any other, with "Add to Next" alone to press, which asks for the stage it is at; with
// other work on the hands it is grey. Once worked on it is filled.
const early = payload<Wire["Shown"]>("first_day").view;
const runs = { mixes: [{ mix: "m", name: "Main", retired: null, parts: [{ kind: "card", card: "x0", share: 10_000, name: "card 0", finished: false }] }],
  opened: early.opened, days: [{ ...early.days[0]!, active: "m", running: "m" }] } satisfies Partial<View>;
const waiting: Partial<Card> = { price: [price("roots", 3, 0)], one_tap: null, queue_as: "tap", may_queue: true, opens_at: 60, group: "could_start" };
const states = (): string[] => ["ready", "unready", "busy", "running"].filter((s) => row(p, "x0").classList.contains(s));
p = await up(at([waiting], runs));
assert.deepEqual([states(), row(p, "x0").querySelector(".card-queue")!.hidden], [["unready"], false]);
row(p, "x0").querySelector(".card-queue")!.click();
await wait(5);
assert.deepEqual(p.server.asked.at(-1)!.action, { kind: "set_queue", queue: [{ kind: "tap", card: "x0", times: 1, before_rules: false }], tapped: false });
send(p, at([{ queue_as: "run", one_tap: null, blocked: { reason: "busy", unmet: [], halves: [], short: [], waits_for: [], unfelt: null } }], runs));
assert.deepEqual(states(), ["busy"]);
send(p, at([{ ...waiting, group: "under_way", ready_at: 9e9 }], runs));
assert.deepEqual(states(), ["running"]);

// no card moves while the page is open, whatever becomes of it
const order = (): (string | undefined)[] => p.root.querySelectorAll(".work-card").map((n) => n.querySelector(".card-more")!.dataset["card"]);
p = await up(at([{}, {}, {}]));
assert.deepEqual(order(), ["x0", "x1", "x2"]);
send(p, at([{ price: [price("roots", 3, 0)], one_tap: null }, busy, {}]));
assert.deepEqual(order(), ["x0", "x1", "x2"]);

// what it needs, have and need where it is short, and what it gives, with the store's mark when that is full
const stores = [store("dry wood", 2), store("wattle", 18), store("damp wood", 9)];
p = await up(at([{ price: [price("damp wood", 7, 9)], gives: ["dry wood", "wattle"].map((id) => ({ id, name: id })), upside: "Warmer nights." }, { gives: [], price: [price("roots", 3, 0)], upside: "Warmer nights." }], { stores }));
assert.deepEqual(["x0", "x1"].map((id) => row(p, id).querySelector(".card-upside")!.hidden), [true, false], "gone from a row that gives to a store, kept beside what is short");
const facts = (id: string, on: string): string[] => row(p, id).querySelectorAll(on).map((n) => n.textContent);
assert.deepEqual(facts("x0", ".card-need"), ["damp wood now 9 →  after 2"]);
assert.deepEqual(facts("x0", ".card-need b"), ["2"]);
assert.deepEqual(facts("x0", ".card-give"), ["→ dry wood", "wattle"]);
assert.deepEqual(facts("x0", ".card-full"), ["full"]);
assert.equal(row(p, "x0").querySelectorAll(".card-give")[1]!.nextElementSibling!.textContent, "full", "after the store that is full");
assert.deepEqual(facts("x1", ".card-need b"), ["0 / 3"]);
assert.deepEqual(facts("x1", ".card-give"), [], "a card that makes nothing");

// how often it was done is in the details and not on the row, from the first time on
p = await up(at([{ times: 12 }]));
assert.equal(row(p, "x0").querySelector(".card-count")!.textContent, "");
await tap(p, "x0", ".card-more");
const tally = () => sheet(p, "x0").querySelector(".sheet-tally")!;
assert.deepEqual([tally().textContent, tally().hidden], ["done 12\u00d7", false]);
send(p, at([{ times: 0 }]));
assert.equal(tally().hidden, true);

// "Add to Next" reads "Next 2" once in, and a second press takes the card out
const queue: View["queued"] = [{ kind: "run", times: 1, before_rules: false, after: null, card: "x9", name: "other", work: 5, done_work: 0, held: null, lacks: [] }];
const flat = { price: [price("roots", 3, 0)], one_tap: null, may_queue: true, opens_at: 60 };
p = await up(at([flat], { queued: queue }));
const way = () => row(p, "x0").querySelector(".card-queue")!;
assert.deepEqual([way().textContent, way().getAttribute("aria-pressed")], ["Add to Next", "false"]);
const mine: View["queued"][number] = { kind: "tap", card: "x0", name: "card 0", times: 1, before_rules: false, after: null, held: null, lacks: [], all_day: false, answered: false };
const button = way();
send(p, at([flat], { queued: [...queue, mine] }));
assert.equal(way(), button);
assert.deepEqual([way().textContent, way().getAttribute("aria-pressed"), way().getAttribute("aria-label")], ["Next 2", "true", "Next 2: card 0. Remove"]);
way().click();
await wait(5);
assert.deepEqual(p.server.asked.at(-1)!.action, { kind: "set_queue", queue: [{ kind: "run", times: 1, before_rules: false, card: "x9" }], tapped: false });
// one that waits in Next is flat, even with nothing short: its row would add no second, so "Next 1" is all there is to press
p = await up(at([{}], { queued: [mine] }));
assert.deepEqual([raised(p, "x0"), way().textContent], [false, "Next 1"]);
// what the hands are on is not counted, and stays
p = await up(at([flat], { queued: [...queue, mine], queued_on: 0 }));
assert.equal(way().textContent, "Next 1");
