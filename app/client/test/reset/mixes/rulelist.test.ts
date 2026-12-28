// The day's rules as rows at rest (SC75): every rule in its place, a tap rule by the card's name, a passed one marked, and nothing to set.
// The store holds 200.
import assert from "node:assert/strict";
import { atRest, onScreen, onStore, open, reads, rows, rulesPage, share, units, withCaps, withRules, type Rule } from "./rules";

const RED = "red paint";
const OLD: Rule = { kind: "mix", and_when: null, when: onStore("s01", false, units(2), units(4), RED), mix: "m2" };
const WET: Rule = { kind: "mix", and_when: null, when: { kind: "season", season_id: "wet", name: "The long wet" }, mix: "m1" };
const OTHER: Rule = { kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" };
const TAP: Rule = { kind: "tap", and_when: null, when: onStore("s01", false, share(25), share(75), RED), card: "c01", name: "Repaint the north shed (2)" };
const LONG = "Weekdays, with the long fence";

const p = await rulesPage(withRules([OLD, WET, OTHER, TAP], { passed: [3] }));
assert.deepEqual(rows(p).map(atRest), [
  ["1", RED, "under 2 until 4", "Sundays", "now 41"],
  ["2", "The long wet", "", LONG, "not the long wet"],
  ["", "Otherwise", "", LONG, ""],
  ["4", RED, "under 25% until 75%", "Repaint the north shed (2)", "can't run"],
]);
assert.ok(rows(p)[3]!.classList.contains("passed") && !rows(p)[0]!.classList.contains("passed"));
assert.ok(rows(p).every((r) => r.children.slice(2).every((n) => n.hidden)), "nothing to set at rest");

// an old rule's amount may be more than there is room for: it reads as itself, and as full in percent
const past = await rulesPage(withRules([{ ...OLD, when: onStore("s01", false, units(2), units(1_000_000), RED) }]));
assert.equal(atRest(rows(past)[0]!)[2], "under 2 until 1000000");
open(rows(past)[0]!);
assert.deepEqual(reads(rows(past)[0]!, "until"), ["1000000", "100%", "units"]);

// with no limit to read them against, the amounts are read as they are, with no percent beside them
const loose = await rulesPage((v) => withRules([OLD, TAP])(withCaps({ s01: null })(v)));
assert.equal(atRest(rows(loose)[0]!)[2], "under 2 until 4");
assert.equal(atRest(rows(loose)[1]!)[2], "under 25% until 75%");
open(rows(loose)[0]!);
assert.deepEqual(reads(rows(loose)[0]!, "at"), ["2", "", "units"]);

// a rule that waits on a need, with a mix and with a card, has no marks, at rest or opened
const when = { kind: "need", need: "n01", name: "damp" } as const;
const needy = await rulesPage(withRules([{ kind: "mix", and_when: null, when, mix: "m1" }, { kind: "tap", and_when: null, when, card: "c01", name: "Shake out the blankets" }], { rule_on: 0, holding: [0, 1] }));
assert.deepEqual(rows(needy).slice(0, 2).map(atRest), [["1", "damp", "", LONG, "on now"], ["2", "damp", "", "Shake out the blankets", "rule 1 first"]]);
assert.ok(rows(needy)[0]!.classList.contains("on"));
for (const row of rows(needy).slice(0, 2)) {
  open(row);
  assert.deepEqual([".rule-under", ".rule-mark-at", ".rule-mark-until"].map((c) => onScreen(row.querySelector(c)!)), [false, false, false]);
}

// why a rule on a store isn't on: behind an earlier one that runs, or what the store holds, in the unit of its first mark
const behind = await rulesPage(withRules([OLD, TAP, { ...TAP, when: onStore("s01", true, share(90), share(10), RED) }], { rule_on: 0, holding: [0, 1] }));
assert.deepEqual(rows(behind).slice(0, 3).map((r) => atRest(r)[4]), ["on now, 41 →\u00a04", "rule 1 first", "now 20%"]);

// what the store holds and where the rule lets go, both in the kind of its first mark, whichever way it waits and whatever "until" is kept in
const over = await rulesPage((v) => withRules([{ ...TAP, when: onStore("s01", true, share(90), units(10), RED) }], { rule_on: 0, holding: [0] })(withCaps({ s01: 50 })(v)));
assert.equal(atRest(rows(over)[0]!)[4], "on now, 82% →\u00a020%");

// a share is rounded down, as the amount is: only a full store reads as full
const nearly = await rulesPage((v) => withRules([{ ...TAP, when: onStore("s01", false, share(25), share(75), RED) }])(withCaps({ s01: 41.2 })(v)));
assert.equal(atRest(rows(nearly)[0]!)[4], "now 99%");

// the mix for otherwise is not on while a job of the player's has the hands, or the queue's mix the day
for (const day of [{ job: "c01" }, { running: "m2" }]) {
  const busy = await rulesPage(withRules([OLD], { active: "m1", running: "m1", ...day }));
  assert.ok(!rows(busy).at(-1)!.classList.contains("on"));
  assert.equal(atRest(rows(busy).at(-1)!)[4], "");
}
const free = await rulesPage(withRules([OLD], { active: "m1", running: "m1" }));
assert.equal(atRest(rows(free).at(-1)!)[4], "on now");
