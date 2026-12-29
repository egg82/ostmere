// A pick that isn't confirmed is kept for every link out of its question, until it is answered or its answers or what it costs
// change; it claims nothing (776, SC2).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload, wait } from "../page";

type Shown = Wire["Shown"];
type Question = Wire["Question"];
const hard = payload<Shown>("place/hard"), asked = payload<Shown>("questions").view.questions;
const id = hard.view.cards.find((c) => c.group !== null)!.card;
const base: Wire["View"] = { ...hard.view, goal: { text: "Go there", leads: { to: "card", id }, tallies: [] }, questions: asked };
let view = base;
const q1 = (change: (q: Question) => Question): Wire["View"] => ({ ...base, questions: asked.map((q) => (q.question === "q1" ? change(q) : q)) });
const p = await page(["place/hard"], (s) => {
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view);
  s.act = async (request) => { acted.push(request.action); return { kind: "view", view } as Shown; };
});
const acted: Wire["Action"][] = [];
const one = (sel: string) => { const n = p.root.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const picked = (): string[] => p.root.querySelectorAll(".question-screen .pick").filter((b) => b.getAttribute("aria-pressed") === "true").map((b) => b.dataset["answer"]!);
const openIt = async (): Promise<void> => {
  if (!p.root.querySelector(".waiting-screen")) one(".all-waiting").click();
  await wait(10);
  one('.waiting-list [data-question="q1"]').click();
  await wait(10);
};
const pick = async (): Promise<void> => { one('.question-screen [data-answer="a1"]').click(); await wait(); };
/** By the goal's line out of the question to a card, and `meanwhile` the town becomes this. */
const linkOut = async (meanwhile: Wire["View"] = view): Promise<void> => {
  one(".goal-line").click();
  await wait(10);
  assert.equal(p.root.querySelector(".question-screen"), null);
  p.held.take({ kind: "view", view: view = meanwhile } as Shown);
  await wait(10);
};
const back = async (): Promise<void> => { one(".trail-bar > button").click(); await wait(20); };

await openIt();
await pick();
assert.deepEqual(picked(), ["a1"]);
const chosen = one(".chosen").textContent;

// Back over the link: picked as it was, and nothing was sent
await linkOut();
await back();
assert.deepEqual(picked(), ["a1"]);
assert.equal(one(".chosen").textContent, chosen);
assert.equal(one(".question-screen .main-button").hidden, false);
assert.deepEqual(acted, []);

// and by any other way in; stores that moved meanwhile don't drop it
await linkOut(q1((q) => ({ ...q, answers: q.answers.map((a) => ({ ...a, cost: a.cost.map((c) => ({ ...c, have_units: c.have_units! + 3_600_000 })) })) })));
one('.tab[data-tab="work"]').click();
await openIt();
assert.deepEqual(picked(), ["a1"]);

// what it costs changed: to be picked again
await linkOut(q1((q) => ({ ...q, answers: q.answers.map((a) => (a.answer === "a1" ? { ...a, cost: a.cost.map((c) => ({ ...c, need_units: c.need_units * 2 })) } : a)) })));
await back();
assert.deepEqual(picked(), []);
assert.equal(one(".question-screen .main-button").hidden, true);

// its answers changed: the same
await pick();
await linkOut(q1((q) => ({ ...q, answers: q.answers.slice(0, -1) })));
await back();
assert.deepEqual(picked(), []);

// answered: what was picked is gone with it
await pick();
one(".question-screen .main-button").click();
await wait(20);
assert.equal(acted.length, 1);
assert.equal(p.root.querySelector(".question-screen"), null);
await openIt();
assert.deepEqual(picked(), []);
