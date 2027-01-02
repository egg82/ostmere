// A press made while another action is on its way: at its turn it is sent with that turn's count if what was acted on reads the
// same as when it was pressed, and with the count it was pressed in otherwise, which the server refuses.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { Actions, type Action } from "../../../src/reset/shell/actions";
import { Held } from "../../../src/reset/shell/held";
import type { Reply, Server } from "../../../src/reset/shell/server";
import { stands } from "../../../src/reset/shell/turn/unchanged";
import { payload } from "../page";

type View = Wire["View"];
type Card = Wire["Card"];
type Change = (v: any) => void;   // a test's edit of a copy of a view

const base: View = structuredClone(payload<Wire["Shown"]>("place/hard").view);
const [a, b, c] = base.cards as [Card, Card, Card];
Object.assign(a, { one_tap: "start", price: [{ store: "s01", name: "paint", one: null, need_units: 100, have_units: 500 }],
  settings: [{ setting: "t1", name: "Colour", at_place: null, option: "o1", options: [{ option: "o1", name: "Red", effect: null, cost: [], blocked: null }, { option: "o2", name: "Green", effect: null, cost: [], blocked: null }], counts_from: null }] });
Object.assign(c, { queue_as: "run" });
base.roads = [{ road: "r1", name: "Road", raids: null, loses: [], guards: [], standing: [], turned: null, posted: [], forecast: false,
  settings: [{ setting: "t2", name: "Boats", at_place: null, option: "big", options: [{ option: "big", name: "Barges", effect: null, cost: [], blocked: null }, { option: "small", name: "Skiffs", effect: null, cost: [], blocked: null }], counts_from: null }] }];
base.queued = [{ kind: "run", times: 1, before_rules: false, after_job: null, card: b.card, name: b.name, done_work: 0, left_s: null, work: 100, held: null, kept_stores: [], lacks: [] }];
base.days[0]!.rules = [{ kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" }];
base.party_order = { who: "hand", twice: false, me: "never" };

const after = (change: Change, from: View = base): View => {
  const v = structuredClone(from);
  change(v);
  v.actions = from.actions + 1;
  return v;
};
const other: Change = (v) => { v.cards[1].out = [{ id: "p09", name: "N" }]; v.cards[1].one_tap = "stop"; v.stores[0] && (v.stores[0].name = "x"); };
const q = base.questions[0]!;
const queue = (...rows: Extract<Action, { kind: "set_queue" }>["queue"]): Action => ({ kind: "set_queue", queue: rows, tapped: false });
const run = (card: string): { kind: "run"; card: string; times: number, before_rules: false } => ({ kind: "run", times: 1, before_rules: false, card });

/** `same`: changes that leave what was acted on reading as it did. `differs`: changes after which the press is refused. */
interface Case { action: Action; same: Change[]; differs: Change[] }
const refused = (action: Action): Case => ({ action, same: [], differs: [other, () => undefined] });

const kinds: Record<Action["kind"], Case[]> = {
  send: [{
    action: { kind: "send", card: a.card, person_ids: [] },
    same: [other, (v) => { v.cards[0].done_work = 7; v.cards[0].price[0].have_units = 101; v.cards[0].glows = !v.cards[0].glows; v.cards[0].changes = ["new"]; }],
    differs: [
      (v) => { v.cards[0].one_tap = "stop"; }, (v) => { v.cards[0].price[0].have_units = 99; }, (v) => { v.cards[0].price[0].need_units = 200; },
      (v) => { v.cards[0].stage += 1; }, (v) => { v.cards[0].paragraphs = ["other"]; }, (v) => { v.cards[0].out = [{ id: "p01", name: "N" }]; },
      (v) => { v.cards[0].blocked = { reason: "no", unmet: [], short: [], waits_for: [] }; }, (v) => { v.cards[0].times = 3; },
      (v) => { v.cards[0].back_at = 5; }, (v) => { v.cards[0].usual = ["p01"]; }, (v) => { v.queued.push({ kind: "run", times: 1, before_rules: false, after_job: null, held: null, card: a.card, name: "A", done_work: 0, left_s: null, work: 1, kept_stores: [], lacks: [] }); },
      (v) => { v.cards.splice(0, 1); },
    ],
  }, {
    // people picked: who is out anywhere is part of it, since coats and hurts go with them
    action: { kind: "send", card: a.card, person_ids: ["p01"] },
    same: [(v) => { v.cards[0].done_work = 7; }],
    differs: [other, (v) => { v.cards[0].least = 1; }],
  }],
  order_job: [{
    action: { kind: "order_job", card: a.card, stands: true },
    same: [other, (v) => { v.cards[0].done_work = 7; }],
    differs: [(v) => { v.cards[0].job_order = "stands"; }, (v) => { v.cards.splice(0, 1); }],
  }],
  change_setting: [{
    action: { kind: "change_setting", card: a.card, setting: "t1", option: "o2" },
    same: [other, (v) => { v.cards[0].done_work = 7; v.cards[0].one_tap = "stop"; }],
    differs: [(v) => { v.cards[0].settings[0].option = "o2"; }, (v) => { v.cards[0].settings[0].options.pop(); }, (v) => { v.cards[0].settings = []; }],
  }],
  answer: [{
    action: { kind: "answer", question: q.question, answer: q.answers[0]!.answer },
    same: [other, (v) => { v.questions[0].new = false; }],
    differs: [(v) => { v.questions[0].answers[0].stands = true; }, (v) => { v.questions[0].answers[1].button = "Blue"; },
      (v) => { v.questions[0].answers[0].cost = [{ store: "s01", name: "paint", one: null, need_units: 1, have_units: 2 }]; }, (v) => { v.questions.splice(0, 1); }],
  }],
  drop_mix: [refused({ kind: "drop_mix", mix: "m1" })],
  start_share: [refused({ kind: "start_share", card: a.card, mix: "m1", parts: [] })],
  save_own: [{
    action: { kind: "save_own", owner: "player", shared: "m1", mix: "new-1", name: null, parts: [] },
    same: [other],
    differs: [(v) => { v.days[0].rules = []; }, (v) => { v.mixes[0].parts = []; }],
  }],
  save_mix: [{
    action: { kind: "save_mix", mix: "m1", name: null, parts: [] },
    same: [other, (v) => { v.days[0].running = null; }],
    differs: [(v) => { v.mixes[0].parts.pop(); }, (v) => { v.mixes[0].name = "n"; }, (v) => { v.mixes = []; }],
  }, {
    action: { kind: "save_mix", mix: "new-1", name: "New", parts: [] },
    same: [other],
    differs: [(v) => { v.mixes.push({ mix: "new-1", name: "New", parts: [], retired: null }); }],
  }],
  delete_mix: [{
    action: { kind: "delete_mix", mix: "m1" },
    same: [other],
    differs: [(v) => { v.days[0].rules = []; }, (v) => { v.days[1].active = v.days[1].active === "m1" ? null : "m1"; }, (v) => { v.mixes.push({ mix: "m2", name: "n", parts: [{ kind: "mix", mix: "m1", share: 1 }], retired: null }); },
      (v) => { v.mixes = []; }],
  }],
  run_mix: [{
    action: { kind: "run_mix", owner: "player", mix: "m1" },
    same: [other, (v) => { v.days[1].active = null; }],
    differs: [(v) => { v.days[0].active = null; }, (v) => { v.days[0].rules = []; }, (v) => { v.mixes[0].parts.pop(); }],
  }],
  set_rules: [{
    action: { kind: "set_rules", owner: "player", rules: [], under_next: null },
    same: [other, (v) => { v.days[0].passed = [0]; v.days[1].rules = [{ kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" }]; }],
    differs: [(v) => { v.days[0].rules = []; }, (v) => { v.days.splice(0, 1); }],
  }],
  set_queue: [{
    action: queue(),
    same: [other, (v) => { v.queued[0].done_work = 50; v.queued_on = 0; }],
    differs: [(v) => { v.queued = []; }, (v) => { v.queued.push({ kind: "run", times: 1, before_rules: false, after_job: null, held: null, card: a.card, name: "A", done_work: 0, left_s: null, work: 1, kept_stores: [], lacks: [] }); }],
  }, {
    // one card added: it reads the same too
    action: queue(run(b.card), run(c.card)),
    same: [(v) => { v.cards[0].one_tap = "stop"; v.cards[2].done_work = 3; }],
    differs: [(v) => { v.cards[2].queue_as = null; }, (v) => { v.cards.splice(2, 1); }],
  }, {
    // started now: the first is acted on, though it was in the queue already
    action: { kind: "set_queue", queue: [run(b.card)], tapped: true },
    same: [(v) => { v.cards[0].one_tap = "stop"; }],
    differs: [(v) => { v.cards[1].blocked = { reason: "no", unmet: [], short: [], waits_for: [] }; }],
  }],
  size_carts: [{
    action: { kind: "size_carts", small: true },
    same: [other, (v) => { v.roads[0].posted = ["x"]; v.roads[0].forecast = true; }],
    differs: [(v) => { v.roads[0].settings[0].option = "small"; }, (v) => { v.roads[0].settings = []; }, (v) => { v.roads = []; }],
  }],
  place_people: [refused({ kind: "place_people", person_ids: ["p01"], goes_to: "g1" })],
  name_town_mix: [refused({ kind: "name_town_mix", town_mix: null, name: null })],
  delete_town_mix: [refused({ kind: "delete_town_mix", town_mix: "town_2" })],
  new_town_mix: [refused({ kind: "new_town_mix", person_id: "p01", mix: "new-1", parts: [], name: null })],
  set_order: [refused({ kind: "set_order", which: "chain", ids: [] })],
  set_party_rule: [{
    action: { kind: "set_party_rule", who: "best", twice: false, me: "never" },
    same: [other],
    differs: [(v) => { v.party_order = { who: "hand", twice: false, me: "any" }; }, (v) => { v.party_order = null; }],
  }],
  split_store: [refused({ kind: "split_store", store: "s01", shares: [] })],
  feed_store: [{
    action: { kind: "feed_store", store: base.stores[0]!.store, order: [] },
    same: [other],
    differs: [(v) => { v.stores[0].drains = [{ id: "r1" }]; }, (v) => { v.stores = []; }],
  }],
  pay_bill: [refused({ kind: "pay_bill", line: "b1" })],
  scene_shown: [refused({ kind: "scene_shown", scene_id: "x" })],   // it takes the count of its turn before this is asked
};

for (const [kind, cases] of Object.entries(kinds)) {
  cases.forEach(({ action, same, differs }, i) => {
    same.forEach((change, n) => assert.equal(stands(action, base, after(change)), true, `${kind} ${i}: change ${n} should not refuse it`));
    differs.forEach((change, n) => assert.equal(stands(action, base, after(change)), false, `${kind} ${i}: change ${n} should refuse it`));
  });
}

// through Actions: what count each press goes with when another is ahead of it
async function counts(presses: Action[], answers: Change[], from: View = base): Promise<number[]> {
  const held = new Held(), sent: number[] = [];
  let view = from;
  held.take({ kind: "view", view });
  const server: Pick<Server, "act"> = {
    act: ({ after: count }): Promise<Reply> => {
      sent.push(count);
      if (count !== view.actions) return Promise.resolve({ kind: "refused", why: "stale", blocked: null, cannot_go: [], view });
      view = after(answers.shift()!, view);
      return Promise.resolve({ kind: "view", view });
    },
  };
  const actions = new Actions(server as Server, held);
  await Promise.all(presses.map((p) => actions.act(p)));
  return sent.map((s) => s - from.actions);
}
const start = (card: string): Action => ({ kind: "send", card, person_ids: [] });
const started = (i: number): Change => (v) => { v.cards[i].one_tap = "stop"; v.cards[i].back_at = 9; };

assert.deepEqual(await counts([start(a.card), start(c.card)], [started(0), started(2)]), [0, 1], "a second card, unchanged by the first, goes with its turn's count");
assert.deepEqual(await counts([start(a.card), start(a.card)], [started(0)]), [0, 0], "the same Start twice is one");
assert.deepEqual(await counts([start(a.card), start(c.card)], [(v) => { v.cards[2].blocked = { reason: "no", unmet: [], short: [], waits_for: [] }; }]), [0, 0],
  "a card that the first changed is refused");
assert.deepEqual(await counts([start(a.card), start(b.card), start(c.card)], [started(0), started(1), started(2)]), [0, 1, 2], "and a third");
