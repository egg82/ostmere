// What a new rule has picked, and what Use recommends (SC75): nothing until the player picks it, and the jobs that fit what the rule
// waits on under a heading of their own, over the mixes and the other jobs.
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import type { Page } from "../page";
import { choose, wait } from "../page";
import { all, offered, onScreen, open, pick, picked, press, rows, rulesPage, sent, withRules, type Rule, type View } from "./rules";

const OTHER: Rule = { kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" };
const NEEDS: View["rule_needs"] = [
  { need: "n01", name: "damp", met_by: [{ id: "c02", name: "Repaint the long fence" }] },
  { need: "n02", name: "cold", met_by: [{ id: "c03", name: "Repaint the boat" }] },
  { need: "n03", name: "dull", met_by: [] },
];
const WET: Rule = { kind: "mix", and_when: null, when: { kind: "season", season_id: "dry", name: "Season one" }, mix: "m1" };
/** c01 and c03 make the first store, and no card makes the second. */
const world = (rules: Rule[] = [OTHER], needs = NEEDS) => (v: View): View => ({
  ...withRules(rules)(v), rule_needs: needs,
  cards: v.cards.map((c) => ({ ...c, queue_as: c.queue_as ?? "tap" as const, gives: c.card === "c01" || c.card === "c03" ? [{ id: v.stores[0]!.store, name: v.stores[0]!.name }] : [] })),
});
const make = (p: Page): FakeEl => {
  press(p.root.querySelector(".rule-make")!);
  return rows(p).find((r) => r.classList.contains("open"))!;
};
const adds = (row: FakeEl): string | null => row.querySelector(".rule-add")!.getAttribute("aria-disabled");
const add = (p: Page, row: FakeEl): Promise<unknown[]> => sent(p, () => { press(row.querySelector(".rule-add")!); });
const marked = (row: FakeEl): number => row.querySelectorAll(".mix-tile").filter((t) => t.getAttribute("data-value") !== "" && t.getAttribute("aria-pressed") === "true").length;
/** The groups of Use, each with its heading and its values. */
const groups = (row: FakeEl): [string, string[]][] => row.querySelector(".rule-use")!.parentNode!.querySelectorAll("section")
  .map((s) => [s.querySelector(".group-title")!.textContent, s.querySelectorAll(".mix-tile").map((t) => t.getAttribute("data-value")!)]);
const uses = (row: FakeEl): string[][] => groups(row).map((g) => g[1]);

const p = await rulesPage(world());
const view = p.held.view!;
const [first, second] = view.stores.map((s) => `store ${s.store}`);
const mixes = [...view.mixes.map((m) => `mix ${m.mix}`), "new"];
const jobs = view.cards.map((c) => `tap ${c.card}`);
const rest = (fit: string[]): string[] => jobs.filter((j) => !fit.includes(j));
const word = view.own_words.find((w) => w.word === "heading/rule_fit")?.text;

// nothing is picked, and Add waits for both
let row = make(p);
assert.deepEqual([picked(row, "when"), picked(row, "use"), marked(row), adds(row)], ["", "", 0, "true"]);
assert.ok(![".rule-under", ".rule-mark-at"].some((c) => onScreen(row.querySelector(c)!)), "no side and no marks before a store");
assert.deepEqual(uses(row), [mixes], "no jobs before there is something to wait on");
assert.deepEqual(await add(p, row), []);
pick(row, "when", "need n01");
assert.deepEqual([picked(row, "when"), picked(row, "use"), adds(row)], ["need n01", "", "true"], "a need's card doesn't come picked");
assert.deepEqual(await add(p, row), []);

// a need: what meets it stands first, under its own heading, and nowhere else
assert.deepEqual(uses(row), [["tap c02"], mixes, rest(["tap c02"])]);
assert.ok(word, "the sheets have the word for the group");
assert.equal(groups(row)[0]![0], word);
assert.equal(marked(row), 1, "the need alone: a recommended job is not a picked one");
pick(row, "use", "tap c02");
assert.deepEqual([marked(row), adds(row)], [2, "false"], "one tile in each list");

// the player's pick stays, but a job that was there to meet the need gives way when the need is another
pick(row, "when", "need n02");
assert.deepEqual([picked(row, "use"), uses(row)[0], adds(row)], ["", ["tap c03"], "true"]);
pick(row, "use", mixes[0]!);
pick(row, "when", "need n01");
assert.equal(picked(row, "use"), mixes[0]);

// no card meets it: no heading
pick(row, "when", "need n03");
assert.deepEqual(uses(row), [mixes, jobs]);

// a store under a mark: what makes it; over one: none; and it follows the side as it is turned
pick(row, "when", first!);
assert.deepEqual(uses(row), [["tap c01", "tap c03"], mixes, rest(["tap c01", "tap c03"])]);
pick(row, "use", "tap c01");
press(row.querySelector(".rule-over")!);
assert.deepEqual([uses(row), picked(row, "use")], [[mixes, jobs], "tap c01"]);
press(row.querySelector(".rule-under")!);
assert.deepEqual(uses(row)[0], ["tap c01", "tap c03"]);
pick(row, "when", second!);
assert.deepEqual(uses(row), [mixes, jobs], "nothing makes it");

// a season: no jobs at all, so a picked one goes, and nothing comes in its place
pick(row, "when", "season dry");
assert.deepEqual([uses(row), picked(row, "use"), adds(row)], [[mixes], "", "true"]);
assert.deepEqual(await add(p, row), []);

// Use picked before When is kept, and Add still waits for the When
row = (press(row.querySelector(".rule-back")!), make(p));
pick(row, "use", mixes[0]!);
assert.deepEqual([picked(row, "when"), adds(row)], ["", "true"]);
assert.deepEqual(await add(p, row), []);
pick(row, "when", "need n01");
assert.equal(adds(row), "false");
assert.deepEqual(await add(p, row), all([{ kind: "mix", and_when: null, when: { kind: "need", need: "n01", name: null }, mix: view.mixes[0]!.mix }, OTHER]));

// a need that goes while a new rule waits on it leaves When unpicked again
row = make(p);
pick(row, "when", "need n02");
pick(row, "use", "tap c03");
p.held.view!.rule_needs = [NEEDS[0]!];
pick(row, "use", mixes[0]!);
await wait();
assert.deepEqual([picked(row, "when"), picked(row, "use")], ["", mixes[0]]);

// a rule that is there keeps what it runs, and its Use recommends as a new one's does
const listed = await rulesPage(world([{ kind: "tap", and_when: null, when: { kind: "need", need: "n01", name: "damp" }, card: "c01", name: "Job one" }, WET, OTHER]));
row = rows(listed)[0]!;
open(row);
assert.deepEqual(uses(row)[0], ["tap c02"]);
assert.equal(picked(row, "use"), "tap c01");

// on anybody else's day the jobs are the standing ones that they may do, no load and no stage job, and a pressed one is sent as it is
const LINES = ["c02", "c03", "c05", "c09"];
const others = (over: Partial<Wire["Day"]>) => (v: View): View => {
  const at = world()(v), day = { ...at.days[0]!, owner: "them", name: "Them", person: null, person_ids: ["p01"], may_add: ["c09"], rules: [OTHER], ...over };
  return { ...at, days: [at.days[0]!, day], cards: at.cards.map((c) => ({ ...c, queue_as: null, rule_takes: LINES.includes(c.card), mixable: c.card !== "c05", crews_job: c.card === "c09" })) };
};
// both mixes hold the crew's job, so only its crew is offered them
for (const [kind, may_add, ran, fit, more] of [
  ["person", [], ["new"], ["tap c03"], ["tap c02"]], ["town_mix", [], ["new"], ["tap c03"], ["tap c02"]], ["crew", ["c09"], mixes, [], ["tap c09"]]] as const) {
  const theirs = await rulesPage(others({ kind, may_add: [...may_add], kept_out: kind === "crew" ? [] : ["c09"] }));
  choose(theirs, ".rules-page .head-pick", "them");
  row = make(theirs);
  assert.deepEqual(uses(row), [ran], `${kind}: no jobs before there is something to wait on`);
  pick(row, "when", "season dry");
  assert.deepEqual(uses(row), [ran], `${kind}: none for a season`);
  pick(row, "when", first!);
  assert.deepEqual(uses(row), [fit, ran, more].filter((g) => g.length > 0), kind);
  const job = [...fit, ...more][0]!;
  pick(row, "use", job);
  const made = await add(theirs, row) as { kind: string; owner: string; rules: Rule[] }[];
  assert.deepEqual(made.map((a) => [a.kind, a.owner]), [["set_rules", "them"]], `${kind}: the rule alone, and no mix`);
  assert.deepEqual(made[0]!.rules.map((r) => (r.kind === "tap" ? r.card : r.kind)), [job.slice(4), "mix"]);
  open(rows(theirs)[1]!);
  assert.ok(!uses(rows(theirs)[1]!).flat().some((u) => u.startsWith("tap ")), `${kind}: none under otherwise`);
}

// a sheet with nothing picked shows no tile marked: only the picked tile, and the keyboard's, has a line round it
const drawn = readFileSync("src/reset/css/rules.css", "utf8").split("\n").filter((l) => l.includes(".mix-tile") && /box-shadow|outline|border/.test(l));
assert.ok(drawn.length > 0);
assert.deepEqual(drawn.filter((l) => !/aria-pressed="true"|focus-visible/.test(l.split("{")[0]!)), []);
