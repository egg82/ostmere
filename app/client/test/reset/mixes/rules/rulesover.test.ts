// A rule that can never run again stays in its place, greyed with its reason, and can still be changed though the view has nothing of
// what is gone (SC75).
import assert from "node:assert/strict";
import { atRest, offered, onStore, open, pick, picked, rows, rulesPage, sent, share, units, withRules, type Rule, type View } from "../rules";

const tap = (when: Rule["when"], card = "gone_job", name = "Gone job"): Rule => ({ kind: "tap", when, and_when: null, card, name });
const store = (id: string, name: string): Rule["when"] => onStore(id, false, share(20), share(50), name);
let live = "", job = "";
const p = await rulesPage((v: View) => {
  live = v.stores.find((s) => !s.find && s.at_place === null)!.store;
  job = v.cards.find((c) => c.queue_as !== null)!.card;
  const on = (): Rule["when"] => onStore(live, false, units(1), units(2), "Live");
  return withRules([
    tap(on(), job, "Live job"), tap({ kind: "need", need: "gone_need", name: "Gone need" }, job, "Live job"), tap(store("gone_store", "Gone store"), job, "Live job"),
    tap(on()), tap(on(), job, "Live job"),
  ], { rules_over: [{ rule: 1, over_by: "need" }, { rule: 2, over_by: "store" }, { rule: 3, over_by: "job" }] })(v);
});
const SAID = ["You don't have to watch for this any more.", "This store is gone.", "This job is over."];
const said = (): string[] => rows(p).map((r) => atRest(r)[4]!).map((why) => (SAID.includes(why) ? why : ""));
const grey = (): boolean[] => rows(p).map((r) => r.classList.contains("passed"));
assert.deepEqual(said(), ["", ...SAID, "", ""]);
assert.deepEqual(grey(), [false, true, true, true, false, false]);

// opened, each has its own dead thing picked, and no other rule is offered it
const GONE = ["need gone_need", "store gone_store", "tap gone_job"];
for (const [n, which] of ([null, "when", "when", "use", null] as const).entries()) {
  open(rows(p)[n]!);
  const row = rows(p)[n]!, lists = (["when", "and", "use"] as const).flatMap((w) => offered(row, w));
  assert.deepEqual(GONE.filter((id) => lists.includes(id)), which ? [GONE[n - 1]] : []);
  if (which) assert.equal(picked(row, which), GONE[n - 1]);
}

// one part at a time: another job for the rule whose store is gone leaves the store as it was
open(rows(p)[2]!);
const other = offered(rows(p)[2]!, "use").find((id) => id.startsWith("tap ") && id !== `tap ${job}`)!;
const [asked] = await sent(p, () => { pick(rows(p)[2]!, "use", other); }) as { rules: Rule[] }[];
assert.deepEqual([asked!.rules[2]!.when, asked!.rules.length], [{ ...store("gone_store", ""), name: null }, 5]);
