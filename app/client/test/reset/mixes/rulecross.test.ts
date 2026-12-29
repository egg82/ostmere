// The two marks of a rule on a store (SC75) never cross, read as full past the store's room, and each keeps its own unit.
import assert from "node:assert/strict";
import { type Page } from "../page";
import { all, atRest, nudge, onStore, open, press, reads, rows, rulesPage, sent, share, type, units, withCaps, withRules, mark, type Rule } from "./rules";
import { step } from "../press/handle";

const OTHER: Rule = { kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" };
const rule = (over: boolean, at: object, until: object): Rule => ({ kind: "mix", and_when: null, when: onStore("s00", over, at, until, "buttons"), mix: "m2" });
const opened = (rules: Rule[], cap: number | null = 10): Promise<Page> => rulesPage((v) => withCaps({ s00: cap })(withRules(rules)(v)));
const off = (row: Parameters<typeof mark>[0], which: "at" | "until", way: "less" | "more"): string => mark(row, which).querySelector(`.level-${way}`)!.getAttribute("aria-disabled")!;

// they can't cross, under or at or over: not by a step, not typed
for (const [over, at, until, atWay, untilWay] of [[false, 1, 2, "more", "less"], [true, 2, 1, "less", "more"]] as const) {
  const q = await opened([rule(over, units(at), units(until)), OTHER]);
  const [r] = rows(q);
  open(r!);
  assert.deepEqual([off(r!, "at", atWay), off(r!, "until", untilWay)], ["true", "true"]);
  assert.deepEqual(await sent(q, () => {
    nudge(r!, "at", atWay);
    nudge(r!, "until", untilWay);
    type(r!, "at", over ? "0.5" : "5");
    type(r!, "until", over ? "3" : "0.5");
  }), []);
  assert.deepEqual([reads(r!, "at")[0], reads(r!, "until")[0]], [String(at), String(until)]);
}

// more than the store has room for reads as full, keeps its number, and steps down from the limit
const past = await opened([rule(false, units(2), units(50))]);
open(rows(past)[0]!);
assert.deepEqual(reads(rows(past)[0]!, "until"), ["50", "100%", "units"]);
assert.equal(off(rows(past)[0]!, "until", "more"), "true");
assert.deepEqual(await sent(past, () => { nudge(rows(past)[0]!, "until", "less"); }), all([rule(false, units(2), units(9))].map((r) => ({ ...r, when: { ...r.when, name: null } }))));

// each mark in its own unit: each has its ring, both are said at rest, and a change to the list sends them as they are
const mixed = await opened([rule(false, units(3), share(80)), rule(true, units(2), units(1)), OTHER]);
assert.equal(atRest(rows(mixed)[0]!)[2], "under 3 until 80%");
open(rows(mixed)[0]!);
assert.deepEqual([reads(rows(mixed)[0]!, "at"), reads(rows(mixed)[0]!, "until")], [["3", "30%", "units"], ["8", "80%", "share"]]);
assert.deepEqual(await sent(mixed, () => { step(rows(mixed)[0]!, 1); }),
  all([rule(true, units(2), units(1)), rule(false, units(3), share(80)), OTHER].map((r) => (r.when.kind === "store" ? { ...r, when: { ...r.when, name: null } } : r))));
