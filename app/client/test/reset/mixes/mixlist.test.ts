// The one list of mixes: the running one first with its edge and "on now", the chosen one ticked, which a rule may make two rows,
// three jobs and how many more, a press puts a mix to work and shuts, Edit beside it and New mix at the foot.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const base = payload<Wire["Shown"]>("first_day").view;
const job = (card: string, share: number) => ({ kind: "card" as const, card, share, name: card, finished: false });
const main = { mix: "m", name: "Main", parts: ["a", "b", "c", "d", "e"].map((c) => job(c, 2000)), retired: null };
const night = { mix: "n", name: "Night", parts: [job("a", 3333), job("b", 6667)], retired: null };
const day = { ...base.days[0]!, active: "m", running: "m" };

const asked: unknown[] = [];
const up = (running: string | null): Promise<Page> => page(["first_day"], (server) => {
  const got = payload<Wire["Shown"]>("first_day");
  const sent = { ...got, view: { ...got.view, mixes: [main, night], days: [{ ...day, running, rule_on: running === "n" ? 1 : null }] } };
  server.open = () => Promise.resolve(sent);
  server.act = (a) => { asked.push(a); return Promise.resolve(sent as Wire["Shown"]); };
});
const press = async (node: FakeEl): Promise<void> => { node.dispatchEvent(new FakeEvent("click", { detail: 1 })); await wait(10); };
const rows = (p: Page): FakeEl[] => p.root.querySelectorAll(".th-head .tq-row");
const said = (p: Page): unknown[] => rows(p).map((r) => [r.querySelector(".tq-name")!.textContent, r.classList.contains("on"), r.querySelector(".tq-pick")!.getAttribute("aria-pressed"), r.querySelector(".tq-note")!.textContent]);
const handle = (p: Page): FakeEl => p.root.querySelector(".th-head .th-mix")!;

// with no rule the running one is the chosen one
let p = await up("m");
assert.deepEqual(said(p), [["Main", true, "true", "on now"], ["Night", false, "false", ""]]);
assert.deepEqual(rows(p)[0]!.querySelector(".tq-jobs")!.children.map((n) => n.textContent), ["a 20%", "b 20%", "c 20%", "+2"]);
assert.deepEqual(rows(p)[1]!.querySelector(".tq-jobs")!.children.map((n) => n.textContent), ["a 33%", "b 67%"]);

// a rule runs another: it goes first with the edge, the tick stays on the player's, which says "otherwise"
p = await up("n");
assert.deepEqual(said(p), [["Night", true, "false", "on now, rule 2"], ["Main", false, "true", "Otherwise"]]);
await press(rows(p)[1]!.querySelector(".tq-side")!);
assert.deepEqual(p.root.querySelectorAll(".mix-head .tq-row").map((r) => [r.querySelector(".tq-name")!.textContent, r.querySelector(".tq-note")!.textContent]), [["Night", "on now, rule 2"], ["Main", "Otherwise"]], "the editor's list says so too");
p = await up("n");
assert.deepEqual(rows(p).map((r) => r.querySelector(".tq-pick")!.children[0]!.textContent), ["", "\u2713"]);

// a press puts the mix to work and shuts; the one already chosen asks nothing
await press(handle(p));
assert.equal(handle(p).getAttribute("aria-expanded"), "true");
await press(rows(p)[1]!.querySelector(".tq-pick")!);
assert.equal(handle(p).getAttribute("aria-expanded"), "false");
assert.deepEqual(asked, []);
await press(handle(p));
await press(rows(p)[0]!.querySelector(".tq-pick")!);
assert.deepEqual(asked.map((a) => (a as { action: unknown }).action), [{ kind: "run_mix", owner: day.owner, mix: "n" }]);

// Edit opens that mix, and New mix an empty one
await press(handle(p));
await press(rows(p)[1]!.querySelector(".tq-side")!);
assert.equal(p.root.querySelectorAll(".mix-page li.mt[data-part]").length, main.parts.length);
p = await up("m");
await press(handle(p));
await press(p.root.querySelector(".th-head .mix-new")!);
assert.equal(p.root.querySelectorAll(".mix-page li.mt[data-part]").length, 0);

// on another person's day the places they can go stand first, the one they are on ticked, and a press moves that person there (SC72)
const hard = payload<Wire["Shown"]>("place/hard");
const theirs = hard.view.days.find((d) => d.owner === "p01")!;
const on = { kind: "town_mix" as const, owner: "town_1", name: "Tee" };
const there = { ...hard, view: { ...hard.view,
  days: [...hard.view.days.map((d) => (d === theirs ? { ...d, active: null } : d)), { ...theirs, ...on }],
  people: hard.view.people.map((x) => (x.person === "p01" ? { ...x, in_group: on, can_go: ["town_1", "g1"], crews_to_go: [{ id: "g1", name: "Crew" }] } : x)) } };
const moved: unknown[] = [];
p = await page(["place/hard"], (server) => {
  server.open = () => Promise.resolve(there);
  server.act = (a) => { moved.push(a.action); return Promise.resolve(there); };
});
await press(p.root.querySelector('.tab[data-tab="town"]')!);
await press(p.root.querySelector('.town-tile .person-main[data-person="p01"]')!);
await press(p.root.querySelector(".rule-row .th-mix")!);
assert.deepEqual(p.root.querySelectorAll(".tq-row[data-place]").map((r) => [r.dataset["place"], r.querySelector(".tq-pick")!.getAttribute("aria-pressed")]), [["town_1", "true"], ["g1", "false"]]);
await press(p.root.querySelector('.tq-row[data-place="g1"] .tq-pick')!);
assert.deepEqual(moved, [{ kind: "place_people", person_ids: ["p01"], goes_to: "g1" }]);
