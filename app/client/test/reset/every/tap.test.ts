// A tap on an everyday job after the opening does it, as a tap in the opening does (854): one round, and the card is not opened.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload, wait } from "../page";
import { at, price, row, sheet, tap, type Card } from "../work/tiles";

const base = payload<Wire["Shown"]>("thirty_cards").view;
const LINE: Partial<Card> = { group: "every_day", one_tap: null, queue_as: "run", work: 300, mixable: true };
const GRIT: Card["makes"][number] = { store: "grit", name: "grit", one: null, units: 3_600_000 };
const hourly = (p: Card["price"]): Card["hour"] => ({ price: p, makes: [] });
const view: Wire["View"] = at([
  { ...LINE, round_hour: hourly([]), makes: [GRIT], gives: [{ id: "grit", name: "grit" }] },
  { ...LINE, price: [price("meal", 2, 9)], round_hour: hourly([price("meal", 12, 9)]) },
  { group: "every_day", one_tap: "start", queue_as: null, work: 3600, mixable: true, round_hour: hourly([price("salt", 12, 20)]) },
  { ...LINE, price: [price("salt", 2, 0)], blocked: { reason: null, unmet: [], halves: [], short: [{ store: "salt", name: "salt", one: null, units: 7_200_000 }], waits_for: [], unfelt: null } },
], { days: [{ ...base.days[0]!, owner: "player", job: null }] });

const sent: Wire["Action"][] = [];
const p = await page(["thirty_cards"], (s) => {
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view);
  s.act = async (request) => { sent.push(request.action); return { kind: "view", view } as Wire["Shown"]; };
});
const open = (id: string): boolean => sheet(p, id)?.open === true;
const needs = (id: string): string => row(p, id).querySelector(".card-needs")!.textContent;

// a round's price, not an hour's
assert.ok(needs("x1").includes("meal") && !needs("x1").includes("an hour"), needs("x1"));
assert.ok(row(p, "x3").classList.contains("unready"), "a store short");
assert.ok(row(p, "x0").classList.contains("ready"));

await tap(p, "x0");
await wait(20);
assert.deepEqual(sent.map((a) => a.kind), ["set_queue"]);
assert.ok(!open("x0"), "a tap that starts opens nothing");
await tap(p, "x2");
await wait(20);
assert.deepEqual(sent.at(-1), { kind: "send", card: "x2", person_ids: [] });
assert.ok(!open("x2"));

// short of a store, it opens with what is short, as in the opening
const taken = sent.length;
await tap(p, "x3");
assert.ok(open("x3"));
assert.equal(sent.length, taken);
assert.ok(sheet(p, "x3").querySelector(".card-start")!.textContent.includes("salt"));
