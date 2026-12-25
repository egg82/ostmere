// The rules for jobs with one place (SC27, EN44): the row at the head of the party board, a card's own rule, and why a job waits.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { Action } from "../../../src/reset/shell/actions";
import { stands } from "../../../src/reset/shell/turn/unchanged";
import type { FakeEl } from "../../fake-dom";
import { openSheetOf, page, payload, pickerAt, wait, type Page } from "../page";

type View = Wire["View"];
type Choice = View["party_order"][number];

const board = payload<Wire["Shown"]>("sending/board").view;
const word = (id: string): string => board.own_words.find((w) => w.word === id)!.text;
const ALL: Choice = { who: "hand", twice: false, me: "never", only_card: null };
const view = (rows: Choice[], one: Partial<View["cards"][number]> = {}): View =>
  ({ ...board, party_order: rows, cards: board.cards.map((c) => (c.card === "c21" ? { ...c, one_place: true, every_job: true, ...one } : c)) });

let p!: Page;
let now: View;
/** The server keeps what it is sent. While `held` is a list, its answer waits in it. */
let held: (() => void)[] | null = null;
async function start(first: View): Promise<void> {
  now = first;
  held = null;
  p = await page(["sending/board"], (s) => {
    s.open = () => Promise.resolve({ kind: "view", view: now });
    s.act = (request) => {
      s.asked.push(request);
      const action = request.action;
      assert.ok(action.kind === "set_order");
      now = { ...now, actions: now.actions + 1, party_order: action.picks.map(({ card, ...rest }) =>
        ({ ...rest, only_card: card === null ? null : { id: card, name: card } as Choice["only_card"] })) };
      const reply = { kind: "view" as const, view: now };
      return held ? new Promise((done) => { held!.push(() => done(reply)); }) : Promise.resolve(reply);
    };
  });
}
async function open(id: string): Promise<FakeEl> {
  p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === id)!.click();
  await wait();
  return openSheetOf(p);
}
const rule = (): FakeEl => openSheetOf(p).querySelector(".party-order")!;
const values = (): string[] => ["who", "twice", "me"].map((part) => pickerAt(p, `.order-${part}`).value);
const pick = async (part: string, value: string): Promise<void> => {
  const { button, options } = pickerAt(p, `.order-${part}`);
  button.click();
  options.find((o) => o.getAttribute("data-value") === value)!.click();
  await wait(10);
};
const sent = (): unknown[] => p.server.asked.map((a) => (a.action.kind === "set_order" ? [a.action.which, a.action.ids, a.action.picks] : a.action));
const picks = (...rows: [string, boolean, string, string | null][]) => ["parties", [], rows.map(([who, twice, me, card]) => ({ who, twice, me, card }))];

// no rule can be set yet: nothing of it is on the board
await start(view([]));
await open("c20");
assert.equal(rule().hidden, true);

// a card with more places has nothing of the rule on its board
await start(view([ALL]));
await open("c20");
assert.equal(rule().hidden, true);

// the rule for every job stands at the head of the board, its three parts in the page's own picker, and one tap changes one
await start(view([ALL]));
const c21 = await open("c21");
assert.equal(rule().hidden, false);
const order = c21.querySelector(".card-body")!.children;
assert.ok(order.indexOf(rule()) < order.indexOf(c21.querySelector(".party-board")!), "the rule heads the board");
assert.equal(rule().querySelector(".part-title")!.textContent, word("heading/order_all"));
assert.deepEqual(values(), ["hand", "off", "never"]);
assert.deepEqual(pickerAt(p, ".order-who").offered, ["hand", "rested", "best"]);
await pick("who", "rested");
await pick("twice", "on");
assert.deepEqual(sent(), [picks(["rested", false, "never", null]), picks(["rested", true, "never", null])]);
assert.deepEqual(values(), ["rested", "on", "never"]);

// a card with one place says that the rule for all fills it, can be given its own, and can give it up
await start(view([ALL]));
await open("c21");
const own = (): FakeEl => rule().querySelector(".order-own")!;
assert.deepEqual([rule().querySelector(".part-title")!.hidden, own().textContent], [false, word("order_own")]);
own().click();
await wait(10);
assert.deepEqual(sent(), [picks(["hand", false, "never", null], ["hand", false, "never", "c21"])]);
assert.deepEqual([rule().querySelector(".part-title")!.hidden, own().textContent], [true, word("order_none")]);
await pick("who", "best");
assert.deepEqual(sent()[1], picks(["hand", false, "never", null], ["best", false, "never", "c21"]));
own().click();
await wait(10);
assert.deepEqual(sent()[2], picks(["hand", false, "never", null]));
assert.deepEqual([own().textContent, values()], [word("order_own"), ["hand", "off", "never"]]);

// what is picked stays through a redraw while it is on its way, and what is picked meanwhile is sent after it
await start(view([ALL]));
await open("c21");
held = [];
await pick("who", "rested");
p.held.take({ kind: "view", view: view([ALL], { times: 3 }) });
await wait(5);
assert.equal(values()[0], "rested");
await pick("me", "dark");
assert.deepEqual(values(), ["rested", "off", "dark"]);
held.shift()!();
await wait(10);
held.shift()?.();
await wait(10);
assert.deepEqual(sent()[1], picks(["rested", false, "dark", null]));
assert.deepEqual(values(), ["rested", "off", "dark"]);

// a job that waits for the player shows no rule for all, only the button that gives it its own, which starts with the player picking
const parts = (): boolean[] => [".part-title", ".order-who", ".order-twice", ".order-me"].map((c) => {
  let at: FakeEl = rule().querySelector(c)!;
  while (at !== rule() && !at.hidden) at = at.parentElement!;
  return at.hidden;
});
await start(view([{ ...ALL, who: "rested" }], { every_job: false, if_empty: null }));
await open("c21");
assert.deepEqual([rule().hidden, parts(), own().hidden, own().textContent], [false, [true, true, true, true], false, word("order_own")]);
const line = (): FakeEl => openSheetOf(p).querySelector(".party-empty")!;
assert.deepEqual([line().hidden, line().textContent], [false, word("waits_sent")]);
own().click();
await wait(10);
assert.deepEqual(sent(), [picks(["rested", false, "never", null], ["hand", false, "never", "c21"])]);
assert.deepEqual([parts(), values(), own().textContent], [[true, false, false, false], ["hand", "off", "never"], word("order_none_waits")]);
assert.deepEqual([line().hidden, line().textContent], [false, word("waits_sent")]);

// with a rule of its own that picks, the line that nobody goes unless sent is gone, and why the rule sends nobody still shows
for (const who of ["rested", "best"] as const) {
  await start(view([ALL, { ...ALL, who, only_card: { id: "c21", name: "c21" } as Choice["only_card"] }], { every_job: false, if_empty: null }));
  await open("c21");
  assert.equal(line().hidden, true, who);
}
await start(view([ALL, { ...ALL, who: "best", only_card: { id: "c21", name: "c21" } as Choice["only_card"] }], { every_job: false, if_empty: null, unfilled: "order_you" }));
await open("c21");
assert.deepEqual([line().hidden, line().textContent], [false, word("order_you")]);

// the rule is there to change while the job is out
await start(view([ALL], { out: [{ ...board.cards.find((c) => c.card === "c21")!.at_place!, id: "p05", name: "Somebody" }], back_at: board.at + 3600 }));
await open("c21");
assert.deepEqual([openSheetOf(p).querySelector(".party-board")!.hidden, rule().hidden], [true, false]);

// a job the rule can't fill says why, on its tile with what else it waits for and where the people are listed
for (const why of ["order_nobody", "order_last", "order_you"] as const) {
  await start(view([{ ...ALL, who: "rested" }], { unfilled: why, if_empty: null }));
  const tile = p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === "c21")!.closest(".work-card")!;
  assert.ok(tile.querySelectorAll(".card-need").some((n) => n.textContent === word(why)), `${why}: the tile`);
  const sheet = await open("c21");
  assert.equal(sheet.querySelector(".party-empty")!.textContent, word(why));
}

// a change that was pressed still stands while the rules read the same, and not once they differ
const action: Action = { kind: "set_order", which: "parties", ids: [], picks: [{ who: "best", twice: false, me: "never", card: "c21" }] };
assert.equal(stands(action, view([ALL]), { ...view([ALL]), actions: 9 }), true);
assert.equal(stands(action, view([ALL]), view([{ ...ALL, me: "any" }])), false);
assert.equal(stands(action, view([ALL]), view([ALL], { one_place: false })), false);
