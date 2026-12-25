// A card is a row (SC23): raised it is one button that starts it, filled or flat it is none, and under its name stand what it
// needs and what it gives.
import assert from "node:assert/strict";
import { wait, type Page } from "../page";
import { at, price, row, send, sheet, tap, up, type View } from "./tiles";

const UNIT = 3_600_000;
const store = (name: string, have: number, made_by: string[]): View["stores"][number] => ({
  store: name, name, at_place: null, new: false, now: { since: 0, value: have * UNIT, rate: 0, limit: null }, cap: 18 * UNIT, fills_at: null, empties_at: null,
  sources: [], made_by, split: [], rated: true, went_out: [], untimed: false, wolves: null,
});
const press = (p: Page, id: string) => row(p, id).querySelector(".card-tap")!;
const role = (p: Page, id: string): [string | null, string | null] => [press(p, id).getAttribute("role"), press(p, id).getAttribute("tabindex")];
const open = (p: Page, id: string): string | null => row(p, id).querySelector(".card-more")!.getAttribute("aria-expanded");

// raised, filled, flat: only the raised one is a button
const view = at([{}, { group: "under_way", ready_at: 9e9 }, { price: [price("roots", 3, 0)], one_tap: null }]);
let p = await up(view);
assert.deepEqual([role(p, "x0"), role(p, "x1"), role(p, "x2")], [[null, "0"], ["group", "-1"], ["group", "-1"]]);
const asked = p.server.asked.length;
for (const id of ["x1", "x2"]) {
  await tap(p, id);
  assert.equal(open(p, id), "false", `${id}: not a button, a press does nothing`);
}
assert.equal(p.server.asked.length, asked);
// the same node all along, as it starts to be one and stops
const node = press(p, "x0");
send(p, at([{ group: "under_way", ready_at: 9e9 }, {}, {}]));
assert.equal(press(p, "x0"), node);
assert.deepEqual([role(p, "x0"), role(p, "x1")], [["group", "-1"], [null, "0"]]);

// what it needs, have and need where it is short, and what it gives, with the store's mark when that is full
const stores = [store("dry wood", 2, ["x0"]), store("wattle", 18, ["x0"]), store("damp wood", 9, [])];
p = await up(at([{ price: [price("damp wood", 7, 9)] }, { price: [price("roots", 3, 0)] }], { stores }));
const facts = (id: string, on: string): string[] => row(p, id).querySelectorAll(on).map((n) => n.textContent);
assert.deepEqual(facts("x0", ".card-need"), ["damp wood 7"]);
assert.deepEqual(facts("x0", ".card-need b"), ["7"]);
assert.deepEqual(facts("x0", ".card-give"), ["→ dry wood", "wattle"]);
assert.deepEqual(facts("x0", ".card-full"), ["full"]);
assert.equal(row(p, "x0").querySelectorAll(".card-give")[1]!.nextElementSibling!.textContent, "full", "after the store that is full");
assert.deepEqual(facts("x1", ".card-need b"), ["0 / 3"]);
assert.deepEqual(facts("x1", ".card-give"), [], "a card that makes nothing the player has");

// how often it was done goes to the details
p = await up(at([{ times: 12 }]));
assert.equal(row(p, "x0").querySelector(".card-count")!.textContent, "");
await tap(p, "x0", ".card-more");
assert.equal(sheet(p, "x0").querySelector(".sheet-tally")!.textContent, "12");

// "When ready" reads "Next 2" once in, and a second press takes the card out
const queue: View["queued"] = [{ kind: "run", card: "x9", name: "other", work: 5, done_work: 0 }];
const flat = { price: [price("roots", 3, 0)], one_tap: null, opens_at: 60 };
p = await up(at([flat], { queued: queue }));
const way = () => row(p, "x0").querySelector(".card-queue")!;
assert.deepEqual([way().textContent, way().getAttribute("aria-pressed")], ["When ready", "false"]);
const mine: View["queued"][number] = { kind: "tap", card: "x0", name: "card 0", until_stages: 1 };
const button = way();
send(p, at([flat], { queued: [...queue, mine] }));
assert.equal(way(), button);
assert.deepEqual([way().textContent, way().getAttribute("aria-pressed"), way().getAttribute("aria-label")], ["Next 2", "true", "Next 2: card 0. Remove"]);
way().click();
await wait(5);
assert.deepEqual(p.server.asked.at(-1)!.action, { kind: "set_queue", queue: [{ kind: "run", card: "x9" }], tapped: false });
// what the hands are on is not counted, and stays
p = await up(at([flat], { queued: [...queue, mine], queued_on: 0 }));
assert.equal(way().textContent, "Next 1");
