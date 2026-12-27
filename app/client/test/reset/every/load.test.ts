// A job that is laid a load at a time (SC24): the same tile as the other everyday jobs. A tap lays a load, its bar runs once with
// nobody's hands on it, it has no plus, and it says what keeps it as any tile does.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload, wait } from "../page";
import { at, price, row, send, sheet, tap, type Card } from "../work/tiles";

const base = payload<Wire["Shown"]>("thirty_cards").view;
const LOAD: Partial<Card> = {
  group: "every_day", queue_as: "load", mixable: false, may_queue: false, one_tap: "start", work: 0, tap_takes: 1800, hour: null, price: [price("damp", 3, 9)],
};
const ITEM = 3_600_000;
const lying = (value: number, rate = 2000): Partial<Card> => ({
  ...LOAD, one_tap: null, tap_takes: null, price: [price("damp", 3, 1)], fill: { since: base.at, value, rate, limit: null }, ready_at: rate ? base.at + 900 : null,
});
const view = at([
  LOAD,
  lying(ITEM / 2),
  { ...LOAD, one_tap: null, price: [price("damp", 3, 1)], blocked: { short: [{ store: "damp", name: "damp", one: null, units: 2 * ITEM }], unmet: [], halves: [], waits_for: [], reason: null, unfelt: null } },
  { ...lying(0, 0), no_room: true },
  lying(ITEM),
], { days: [{ ...base.days[0]!, owner: "player", job: null }] });

const sent: Wire["Action"][] = [];
const p = await page(["thirty_cards"], (s) => {
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view);
  s.act = async (request) => { sent.push(request.action); return { kind: "view", view } as Wire["Shown"]; };
}, () => base.at);
const part = (id: string, cls: string) => row(p, id).querySelector(cls)!;
const is = (id: string, ...classes: string[]): boolean[] => classes.map((c) => row(p, id).classList.contains(c));
const needs = (id: string): string => (part(id, ".card-needs").hidden ? "" : part(id, ".card-needs").textContent);
const fill = (id: string) => row(p, id).querySelector(".card-fill");

assert.deepEqual(["x0", "x1", "x2", "x3", "x4"].map((id) => part(id, ".card-queue").hidden), [true, true, true, true, true], "no plus");
// nothing lies: what it takes and how long
assert.deepEqual(is("x0", "every-day", "running", "ready", "unready"), [true, false, true, false]);
assert.equal(part("x0", ".card-foot").textContent, "30 minutes");
assert.ok(needs("x0").includes("damp"));
assert.equal(fill("x0"), null);

// one lies there: filled and not raised, the time left, and nothing of the next load's price
assert.deepEqual(is("x1", "running", "ready", "unready"), [true, false, false]);
assert.equal(needs("x1"), "");
assert.equal(part("x1", ".card-foot").textContent, "15m 0s");
assert.ok(!fill("x1")!.classList.contains("turns"), "it runs once");
assert.deepEqual([fill("x1")!.style["--from"], fill("x1")!.style["--left"]], ["0.5", "900s"]);
// at its end, before the news of it, the bar stays full
assert.deepEqual([fill("x4")!.style["--from"], fill("x4")!.style["--left"]], ["1", "0s"]);

// too little to lay one
assert.deepEqual(is("x2", "unready", "ready"), [true, false]);
assert.ok(needs("x2").includes("damp"));
// it waits on the wall, with no room for what it brings
assert.deepEqual(is("x3", "running", "unready"), [false, true]);
assert.ok(fill("x3")!.classList.contains("still"));

await tap(p, "x0");
assert.deepEqual(sent, [{ kind: "send", card: "x0", person_ids: [] }]);
await tap(p, "x1");
assert.equal(sent.length, 1, "a load lies there: the tap opens it");
assert.equal(sheet(p, "x1").querySelector(".card-ask")!.hidden, true, "no share to ask for");
sheet(p, "x1").close();

// its bar is begun once, and a view with the same load keeps it
const bar = fill("x1");
send(p, { ...view });
await wait();
assert.equal(fill("x1"), bar);
