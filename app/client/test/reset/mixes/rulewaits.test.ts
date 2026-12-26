// A new rule that waits on a need (SC75): no side and no marks, and it runs a mix or a card that meets that need.
import assert from "node:assert/strict";
import type { FakeEl } from "../../fake-dom";
import { wait, choose, type Page } from "../page";
import { all, mark, offered, onScreen, open, pick, picked, press, rows, rulesPage, sent, withCaps, withRules, type Rule, type View } from "./rules";
import { step } from "../press/handle";

const OTHER: Rule = { kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" };
const NEEDS: View["rule_needs"] = [
  { need: "n01", name: "damp", met_by: [{ id: "c02", name: "Repaint the long fence" }, { id: "c03", name: "Repaint the boat" }] },
  { need: "n02", name: "cold", met_by: [{ id: "c04", name: "Repaint the green door" }] },
];
const needy = (needs = NEEDS, rules: Rule[] = [OTHER]) => (v: View): View => ({ ...withRules(rules)(v), rule_needs: needs });
const make = (p: Page): FakeEl => {
  press(p.root.querySelector(".rule-make")!);
  return rows(p).find((r) => r.classList.contains("open"))!;
};
const levelled = (row: FakeEl): boolean[] => [row.querySelector(".rule-under")!, mark(row, "at"), mark(row, "until")].map(onScreen);
const add = (p: Page, row: FakeEl): Promise<unknown[]> => sent(p, () => { press(row.querySelector(".rule-add")!); });
const waits = (need: string): object => ({ kind: "need", need, name: null });

const p = await rulesPage(needy());
const view = p.held.view!;
const stores = view.stores.map((s) => `store ${s.store}`);
const mixes = view.mixes.map((m) => `mix ${m.mix}`);
const taps = view.cards.filter((c) => c.queue_as !== null).map((c) => `tap ${c.card}`);
let row = make(p);
assert.deepEqual(offered(row, "when"), ["need n01", "need n02", "season dry", ...stores], "the needs come first, by name");
assert.deepEqual(row.querySelector(".rule-when")!.parentNode!.querySelectorAll(".mix-tile").slice(0, 2).map((t) => t.textContent), ["damp", "cold"]);
pick(row, "when", "need n01");
assert.deepEqual(levelled(row), [false, false, false], "a need has its own levels");
assert.deepEqual(offered(row, "use"), ["tap c02", "tap c03", ...mixes, "new", ...taps.filter((t) => t !== "tap c02" && t !== "tap c03")], "every job, whatever the need");
pick(row, "use", mixes[1]!);
assert.equal(picked(row, "use"), mixes[1], "and another choice stays");
pick(row, "when", "need n02");
assert.equal(picked(row, "use"), mixes[1]);

pick(row, "when", stores[0]!);
assert.deepEqual(levelled(row), [true, true, true]);
assert.deepEqual(offered(row, "use").sort(), [...mixes, "new", ...taps].sort());
pick(row, "use", "tap c01");
pick(row, "when", "need n01");
pick(row, "use", mixes[0]!);
assert.deepEqual(await add(p, row), all([{ kind: "mix", and_when: null, when: waits("n01"), mix: view.mixes[0]!.mix }, OTHER]));

row = make(p);
pick(row, "when", "need n02");
pick(row, "use", "tap c04");
const second = await add(p, row) as { rules: unknown[] }[];
assert.deepEqual(second[0]!.rules[1], { kind: "tap", and_when: null, when: waits("n02"), card: "c04", name: null });

// a need that goes while a rule on it is being made is to be picked again
row = make(p);
pick(row, "when", "need n02");
p.held.view!.rule_needs = [NEEDS[0]!];
pick(row, "use", mixes[1]!);
await wait();
assert.deepEqual([picked(row, "when"), levelled(row)], ["", [false, false, false]]);

// no store has a limit: a need is enough to make a rule
const loose = await rulesPage((v) => needy()(withCaps(Object.fromEntries(v.stores.map((s) => [s.store, null])))(v)));
assert.equal(loose.root.querySelector(".rule-make")!.hidden, false);
row = make(loose);
assert.deepEqual([offered(row, "when").slice(0, 2), picked(row, "use"), levelled(row)], [["need n01", "need n02"], "", [false, false, false]]);

// only the player's day taps a card
const theirs = await rulesPage((v) => {
  const got = needy()(v);
  return { ...got, days: [got.days[0]!, { ...got.days[0]!, owner: "w01", name: "Wren", rules: [] }] };
});
choose(theirs, ".head-pick", "w01");
row = make(theirs);
pick(row, "when", "need n01");
assert.deepEqual([offered(row, "use"), picked(row, "use")], [[...mixes, "new"], ""]);
assert.equal(row.querySelector(".rule-add")!.getAttribute("aria-disabled"), "true");
assert.deepEqual(await add(theirs, row), []);
pick(row, "use", mixes[0]!);
assert.deepEqual(await add(theirs, row), all([{ kind: "mix", and_when: null, when: waits("n01"), mix: view.mixes[0]!.mix }], "w01"));

// a rule on a need moves like any other
const cold: Rule = { kind: "mix", and_when: null, when: { kind: "need", need: "n02", name: null }, mix: "m1" };
const tap: Rule = { kind: "tap", and_when: null, when: { kind: "need", need: "n01", name: "damp" }, card: "c02", name: "Repaint the long fence" };
const listed = await rulesPage(needy(NEEDS, [cold, tap, OTHER]));
open(rows(listed)[1]!);
assert.deepEqual(await sent(listed, () => { step(rows(listed)[1]!, -1); }), all([{ ...tap, when: waits("n01"), name: null }, cold, OTHER]));

// a rule in the list keeps the job it runs when what it waits on changes; only one that was there to meet another need gives way
const stored: Rule = { kind: "tap", and_when: null, when: { kind: "store", store: stores[0]!.slice(6), over: false, comes_on: { kind: "units", units: 3_600_000 }, lets_go: { kind: "share", share: 10_000 }, name: null }, card: "c01", name: "Paint" };
const keeps = await rulesPage(needy(NEEDS, [stored, OTHER]));
open(rows(keeps)[0]!);
pick(rows(keeps)[0]!, "when", "need n01");
assert.equal(picked(rows(keeps)[0]!, "use"), "tap c01", "a store rule's job stays");
pick(rows(keeps)[0]!, "when", "need n02");
assert.equal(picked(rows(keeps)[0]!, "use"), "tap c01", "and one that met neither");
pick(rows(keeps)[0]!, "use", "tap c02");
pick(rows(keeps)[0]!, "when", "need n01");
pick(rows(keeps)[0]!, "when", "need n02");
assert.equal(picked(rows(keeps)[0]!, "use"), "tap c04", "one there to meet the other need gives way to this need's card");
