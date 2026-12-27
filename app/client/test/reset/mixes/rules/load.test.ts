// A rule on a job that is laid a load at a time (SC75): offered under "Use" in the player's own list, and its row reads as any
// job's. Next takes no such job, so with no other in the view the rules page has no row for Next.
import assert from "node:assert/strict";
import { atRest, open, offered, press, rows, rulesPage, withRules, type Rule, type View } from "../rules";

const LAY: Rule = { kind: "tap", and_when: null, when: { kind: "store", store: "s", over: false, comes_on: { kind: "units", units: 3_600_000 }, lets_go: { kind: "units", units: 7_200_000 }, name: null }, card: "c01", name: null };
/** Every job of the view but c01 takes nothing, and c01 is laid a load at a time. */
const onlyLoad = (v: View): View => {
  const store = v.stores[0]!.store;
  const rule = { ...LAY, when: { ...LAY.when, store } } as Rule;
  return withRules([rule])({ ...v, queued: [], cards: v.cards.map((c) => ({ ...c, queue_as: c.card === "c01" ? "load" : null })) });
};

const p = await rulesPage(onlyLoad);
const name = p.held.view!.cards.find((c) => c.card === "c01")!.name;
assert.equal(atRest(rows(p)[0]!)[3], name);
assert.equal(p.root.querySelector(".rule-next"), null, "no row for Next");
open(rows(p)[0]!);
assert.ok(offered(rows(p)[0]!, "use").includes("tap c01"));
press(rows(p)[0]!.querySelector(".rule-close")!);
