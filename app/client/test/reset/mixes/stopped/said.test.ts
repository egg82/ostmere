// A mix that has stopped says so wherever it stands (SC43): its row in the list, the editor's head, a rule that names it and the
// town's tile. It is greyed or said, and is never said to be on.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../../fake-dom";
import { changed, page, payload, wait, type Page } from "../../page";
import { atRest, rows as ruleRows, rulesPage, withRules } from "../rules";

const base = payload<Wire["Shown"]>("first_day").view;
const job = (card: string, share: number) => ({ kind: "card" as const, card, share, name: card, finished: false });
const retired = { id: "a", name: "Old", heir: { id: "z", name: "Better" } };
const SAID = "Old is over, so this mix has stopped. Better takes its place.";
const main = { mix: "m", name: "Main", parts: [job("a", 10_000)], retired };
const night = { mix: "n", name: "Night", parts: [job("b", 10_000)], retired: null };
const day = { ...base.days[0]!, active: "m", running: "m" };

const up = (change: Partial<Wire["View"]>): Promise<Page> => page(["first_day"], (server) => {
  const got = payload<Wire["Shown"]>("first_day");
  server.open = () => Promise.resolve({ ...got, view: { ...got.view, mixes: [main, night], days: [day], ...change } });
});
const press = async (node: FakeEl): Promise<void> => { node.dispatchEvent(new FakeEvent("click", { detail: 1 })); await wait(10); };
const listed = (p: Page, at: string): unknown[] => p.root.querySelectorAll(`${at} .tq-row`).map((r) =>
  [r.querySelector(".tq-name")!.textContent, r.classList.contains("stopped"), r.classList.contains("on"), r.querySelector(".tq-note")!.textContent, r.querySelector(".tq-stopped")!.textContent]);

// the list: the one that would run is not on, and a stopped one that is not chosen says it too
let p = await up({});
assert.deepEqual(listed(p, ".th-head"), [["Main", true, false, "", SAID], ["Night", false, false, "", ""]]);
p = await up({ mixes: [{ ...night, retired }, main], days: [{ ...day, running: "m", rule_on: 1 }] });
assert.deepEqual(listed(p, ".th-head"), [["Main", true, false, "", SAID], ["Night", true, false, "", SAID]]);

// the editor's head: not on, on its own page or another's, and no percent beside its name
const headed = async (at: number): Promise<unknown[]> => {
  const q = await up({ days: [{ ...day, mix_has: 10_000 }] });
  await press(q.root.querySelectorAll(".th-head .tq-side")[at]!);
  return [q.root.querySelector(".mix-head .mt-on")!.textContent, q.root.querySelector(".mix-head .mt-has")!.hidden];
};
assert.deepEqual(await headed(0), ["", true], "its own");
assert.equal((await headed(1))[0], "", "of the other");

// the rules: the row that names it says why, and none says that it is on
const rules = await rulesPage((v) => ({
  ...withRules([{ kind: "mix", when: { kind: "store", store: v.stores[0]!.store, over: true, comes_on: { kind: "share", share: 5000 }, lets_go: { kind: "share", share: 4000 }, name: null }, and_when: null, mix: v.mixes[0]!.mix },
    { kind: "mix", when: { kind: "otherwise" }, and_when: null, mix: v.mixes[0]!.mix }], { active: v.mixes[0]!.mix, running: v.mixes[0]!.mix, passed: [0], job: null })(v),
  mixes: [...v.mixes.map((m, i) => (i ? m : { ...m, retired })), night],
}));
assert.deepEqual(ruleRows(rules).map((r) => [r.querySelector(".rule-stopped")!.textContent, atRest(r)[4] === "on now", r.classList.contains("on")]), [[SAID, false, false], [SAID, false, false]]);

// the reason has the row's width under both sides, not the narrow one of what the rule runs
assert.deepEqual(ruleRows(rules).map((r) => r.querySelector(".rule-stopped")!.parentElement!.className), ["rule-line", "rule-line"]);

// the list a rule picks its mix from: dimmed and said, and picked like any other (908)
await press(ruleRows(rules)[0]!.querySelector(".rule-tap")!);
const tiles = (mix: string): FakeEl[] => rules.root.querySelectorAll(".mix-tile").filter((t) => t.getAttribute("data-value") === `mix ${mix}`);
const [gone, fine] = [rules.held.view!.mixes[0]!, night].map((m) => tiles(m.mix)[0]!) as [FakeEl, FakeEl];
assert.deepEqual([gone, fine].map((t) => [t.classList.contains("stopped"), t.querySelector(".tile-note")!.textContent]), [[true, SAID], [false, ""]]);
assert.equal(gone.getAttribute("aria-disabled"), null);

// their tile on Town: the split is greyed
const hard = payload<Wire["Shown"]>("place/hard").view;
const theirs = hard.days.slice(1).find((d) => d.kind === "person")!;
const on = theirs.running ?? theirs.active;
const town = async (gone: Wire["View"]["mixes"][number]["retired"]): Promise<FakeEl[]> => {
  const q = await page(["place/hard"], (server) => {
    const open = server.open.bind(server);
    server.open = async () => changed(await open(), (v) => ({ ...v, mixes: v.mixes.map((m) => (m.mix === on ? { ...m, retired: gone } : m)), people: v.people.map((x) => (x.person === theirs.owner ? { ...x, in_group: { kind: "own_mix" as const, owner: x.person, name: "" } } : x)) }));
  });
  await press(q.root.querySelector('.tab[data-tab="town"]')!);
  return q.root.querySelectorAll(`.town-tile .person-main[data-person="${theirs.owner}"] .person-mix`);
};
assert.deepEqual((await town(retired)).map((n) => n.classList.contains("stopped")), [true]);
assert.deepEqual((await town(null)).map((n) => n.classList.contains("stopped")), [false]);
