// A tap on an everyday job after the opening does it, as a tap in the opening does (854): one round, and the card is not opened.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { untilNext } from "../../../src/reset/keep";
import { lasting } from "../../../src/reset/shell/clock";
import { changed, page, payload, wait } from "../page";
import { at, price, row, send, sheet, tap, type Card } from "../work/tiles";

const base = payload<Wire["Shown"]>("thirty_cards").view;
const LINE: Partial<Card> = { group: "every_day", one_tap: null, queue_as: "run", work: 300, mixable: true };
const GRIT: Card["makes"][number] = { store: "grit", name: "grit", one: null, units: 3_600_000 };
const hourly = (p: Card["price"]): Card["hour"] => ({ price: p, makes: [] });
const view: Wire["View"] = at([
  { ...LINE, round_hour: hourly([]), makes: [GRIT], gives: [{ id: "grit", name: "grit" }] },
  { ...LINE, price: [price("meal", 2, 9)], round_hour: hourly([price("meal", 12, 9)]) },
  { group: "every_day", one_tap: "start", queue_as: null, work: 3600, mixable: true, round_hour: hourly([price("salt", 12, 20)]) },
  { ...LINE, price: [price("salt", 2, 0)], blocked: { reason: null, unmet: [], halves: [], short: [{ store: "salt", name: "salt", one: null, units: 7_200_000 }], waits_for: [], unfelt: null } },
  // a job that is no line, with a round of four seconds: the server says it by the hour too
  { card: "cook_roots", group: "every_day", one_tap: "start", queue_as: null, work: 4, mixable: true, paragraphs: [], price: [price("roots", 3, 9)], round_hour: hourly([price("roots", 2700, 9)]) },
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
assert.ok(needs("cook_roots").includes("roots") && !/an hour|2,?700/.test(needs("cook_roots")), needs("cook_roots"));
row(p, "cook_roots").querySelector(".card-more")!.click();
await wait(20);
assert.ok(sheet(p, "cook_roots").textContent.includes("roots") && !/2,?700/.test(sheet(p, "cook_roots").textContent), sheet(p, "cook_roots").textContent);
sheet(p, "cook_roots").close();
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
sheet(p, "x3").close();

// the round is on: a hand with skill ends it sooner than its work says, and the page goes by when it ends
const BUSY = { reason: "Not now", unmet: [], halves: [], short: [], waits_for: [], unfelt: null };
const filling: Card["fill"] = { since: base.at, value: 0, rate: 36_000, limit: null };
const running = (ready: number): Wire["View"] => ({
  ...view, days: [{ ...view.days[0]!, job: "x0" }], queued: [{ kind: "run", times: 1, before_rules: false, after_job: null, card: "x0", name: "card 0", left_s: null, work: 300, done_work: 30, held: null, kept_stores: [], lacks: [] }], queued_on: 0,
  cards: view.cards.map((c) => (c.card === "x0" ? { ...c, ready_at: view.at + ready, progress: { since: view.at, done_ms: 30000, gain_ms: Math.round(270000 / ready), whole_ms: 300000 }, fill: filling } : c.card === "x1" ? { ...c, blocked: BUSY } : c)),
});
send(p, running(200));
const foot = (): string => row(p, "x0").querySelector(".card-foot")!.textContent;
const bar = () => row(p, "x0").querySelector(".card-fill")!;
assert.equal(foot(), lasting(200));
assert.ok(!bar().classList.contains("turns"), "it runs to its end once");
assert.ok(Math.abs(parseFloat(bar().style["--left"]!) - 200) < 1, bar().style["--left"]);
assert.ok(Math.abs(parseFloat(bar().style["--from"]!) - 0.1) < 0.01, "from what is done");
assert.equal(untilNext(running(4)), 4000);
// another tile is greyed by the hands as in the opening, and its tap says why
assert.ok(row(p, "x1").classList.contains("busy"));
assert.ok(!needs("x1").includes("Not now"));
await tap(p, "x1");
assert.ok(open("x1"));
assert.equal(sheet(p, "x1").querySelector(".card-start")!.textContent, "Your hands are busy until this bar is full: card 0");
assert.equal(sent.length, taken);
sheet(p, "x1").close();

// the round is over: the mix's bar goes round again
send(p, { ...view, cards: view.cards.map((c) => (c.card === "x0" ? { ...c, fill: filling } : c)) });
assert.ok(bar().classList.contains("turns"));

// out with a party: the tile says so before the tap, and the tap says it too
send(p, { ...view, cards: view.cards.map((c) => (c.card === "x0" ? { ...c, blocked: BUSY, cannot_go: [{ person: "player", name: "You", because: "far trip" }] } : c)) });
assert.ok(needs("x0").includes("You: far trip"), needs("x0"));
assert.ok(row(p, "x0").classList.contains("unready"));
await tap(p, "x0");
assert.ok(open("x0"));
assert.ok(sheet(p, "x0").querySelector(".card-start")!.textContent.includes("You: far trip"));
assert.equal(sent.length, taken);

// for a need alone that nobody can have now: dimmed, with that as its reason
send(p, { ...view, cards: view.cards.map((c) => (c.card === "x0" ? { ...c, blocked: { ...BUSY, reason: null, waits_for: ["unfelt" as const], unfelt: "hungry" } } : c)) });
assert.ok(row(p, "x0").classList.contains("unready") && !row(p, "x0").classList.contains("ready"));
assert.ok(needs("x0").includes("not hungry"), needs("x0"));

// full: the tile says so by its own marks, whether or not the mix has the line, and nothing is said of the hands; the opened card says no more
send(p, { ...view, cards: view.cards.map((c) => (c.card === "x0" ? { ...c, no_room: true, blocked: BUSY, ready_at: view.at + 100 } : c)) });
assert.ok(row(p, "x0").classList.contains("unready"));
assert.ok(!needs("x0").includes("Not now"), needs("x0"));
await tap(p, "x0");
assert.ok(open("x0"));
assert.equal(sheet(p, "x0").querySelector(".card-start")!.textContent, "full");
assert.equal(sent.length, taken);
sheet(p, "x0").close();

// full, and a started build takes what it makes: it says where that goes, where "full" stands, on the tile and on the opened card (863)
const stocked = view.stores.map((s) => (s.store === "grit" ? { ...s, amount: { since: base.at, value: 3_600_000, rate: 0, limit: null }, cap: 3_600_000 } : s));
const built: Wire["View"] = { ...view, stores: [...stocked.filter((s) => s.store !== "grit"), { ...base.stores[0]!, store: "grit", name: "grit", amount: { since: base.at, value: 3_600_000, rate: 0, limit: null }, cap: 3_600_000 }],
  cards: view.cards.map((c) => (c.card === "x0" ? { ...c, laid_for: { id: "x2", name: "card 2" } } : c)) };
send(p, built);
assert.equal(row(p, "x0").querySelector(".card-gives")!.querySelector(".card-full")!.textContent, "Goes into: card 2");
row(p, "x0").querySelector(".card-more")!.click();
await wait(20);
assert.deepEqual([...sheet(p, "x0").querySelectorAll(".price-row")].map((n) => n.textContent), ["gritGoes into: card 2", "5 minutes"]);
