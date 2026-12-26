// A rule whose mix has been emptied holds and runs nothing, and its row says the day is idle under it (802).
import assert from "node:assert/strict";
import { atRest, rows, rulesPage, withRules, type Rule, type View } from "../rules";

const RULES: Rule[] = [{ kind: "mix", and_when: null, when: { kind: "need", need: "n01", name: "damp" }, mix: "m1" }];
const on = (v: View): View => withRules(RULES, { rule_on: 0, holding: [0] })(v);
const why = async (change: (v: View) => View): Promise<string> => atRest(rows(await rulesPage(change))[0]!)[4]!;

assert.equal(await why((v) => ({ ...on(v), mixes: on(v).mixes.map((m) => (m.mix === "m1" ? { ...m, parts: [] } : m)) })), "idle");
assert.equal(await why(on), "on now");
