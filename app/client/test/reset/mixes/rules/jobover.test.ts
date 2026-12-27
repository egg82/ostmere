// A rule whose job is over is greyed in its place, and says so under what it runs (SC75).
import assert from "node:assert/strict";
import { atRest, rows, rulesPage, withRules, type Rule, type View } from "../rules";

const tap: Rule = { kind: "tap", when: { kind: "season", season_id: "dry", name: "The dry" }, and_when: null, card: "c01", name: "Mend the gate" } as Rule;
const p = await rulesPage((v: View) => withRules([tap, tap], { jobs_over: [1], rule_on: null })(v));
const grey = (n: number): boolean => rows(p)[n]!.classList.contains("passed");
assert.deepEqual([grey(0), grey(1)], [false, true]);
assert.equal(atRest(rows(p)[1]!)[4], "This job is over.");
assert.ok(atRest(rows(p)[0]!)[4] !== "This job is over.");
