// The page reads the game again as the next thing in it ends, and a card of the mix can be started before there is a mix.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { keepUp, untilNext } from "../../../src/reset/keep";
import { Actions } from "../../../src/reset/shell/actions";
import { Held } from "../../../src/reset/shell/held";
import { runOnce } from "../../../src/reset/work/run";
import { changed, openSheetOf, page, payload, until } from "../page";

type View = Wire["View"];
const view = payload<Wire["Shown"]>("thirty_cards").view;
const still = (v: View): View => ({ ...v, queued: [], cards: v.cards.map((c) => ({ ...c, ready_at: null, back_at: null, progress: null })) });
const first = (v: View, change: Partial<Wire["Card"]>): View => ({ ...v, cards: v.cards.map((c, i) => (i === 0 ? { ...c, ...change } : c)) });

assert.equal(untilNext(still(view)), 10_000, "nothing is due: the steady beat");
assert.equal(untilNext(first(still(view), { ready_at: view.at + 3 })), 3000);
assert.equal(untilNext(first(still(view), { back_at: view.at + 4 })), 4000);
assert.equal(untilNext(first(still(view), { ready_at: view.at - 5 })), 1000, "what is late isn't asked for without a pause");
const run = { kind: "run" as const, times: 1, before_rules: false, after_job: null, held: null, card: "c01", name: "the c01", done_work: 1, left_s: null, work: 6, kept_stores: [], lacks: [] };
// a round by hand has no end time: its bar says when it is full, and one that stands never is
const bar = (done: number, rate: number): View["cards"][number]["progress"] => ({ since: view.at, done_ms: done, gain_ms: rate, whole_ms: 6000 });
assert.equal(untilNext(first(still(view), { progress: bar(1000, 1000) })), 5000);
assert.equal(untilNext(first(still(view), { progress: bar(5000, 0) })), 10_000, "a bar that stands");

const p = await page(["thirty_cards"]);
let asked = 0;
const server = { ...p.server, open: () => { asked++; return Promise.resolve({ kind: "view" as const, view: asked === 1 ? first(still(view), { ready_at: view.at }) : still(view) }); } };
const held = new Held(), actions = new Actions(server as never, held);
keepUp(held, actions);
await actions.open();
await until(() => asked > 1);
assert.equal(asked, 2, "asked again once the task was due");

const line = { ...view.cards[0]!, queue_as: "run" as const, one_tap: null, blocked: null };
assert.deepEqual(runOnce(still(view), line), { kind: "set_queue", queue: [{ kind: "run", times: 1, before_rules: false, card: line.card }], tapped: true });
assert.deepEqual(runOnce({ ...still(view), queued: [run] }, { ...line, card: "c02" }),
  { kind: "set_queue", queue: [{ kind: "run", times: 1, card: "c02", before_rules: false }, { kind: "run", times: 1, card: "c01", before_rules: false }], tapped: true }, "it goes before what waits, as a tap does");
assert.deepEqual(runOnce({ ...still(view), queued: [{ ...run, card: line.card }] }, line),
  { kind: "set_queue", queue: [{ kind: "run", times: 2, card: line.card, before_rules: false }], tapped: true }, "one more on the entry in front");
assert.equal(runOnce(still(view), { ...line, queue_as: "tap" }), null);

const sent: unknown[] = [];
const q = await page(["thirty_cards"], (s) => {
  const { open, act } = s;
  Object.assign(s, {
    open: async () => changed(await open.call(s), (v) => first(v, { queue_as: "run", one_tap: null, blocked: null })),
    act: (r: Wire["ActRequest"]) => { sent.push(r.action); return act.call(s, r); },
  });
});
const id = view.cards[0]!.card;
const top = q.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === id)!;
top.click();
openSheetOf(q).querySelector(".card-start .main-button")!.click();
await until(() => sent.length > 0);
assert.deepEqual(sent, [{ kind: "set_queue", queue: [{ kind: "run", times: 1, before_rules: false, card: id }], tapped: true }]);
