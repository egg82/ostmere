// While a job that the player tapped has the hands, no row says "on now": the one that will run says "after" and that job's name
// (SC75). That is the first rule that holds and can run, else Next if an entry of it can start, else otherwise.
import assert from "node:assert/strict";
import type { Page } from "../../page";
import { atRest, onStore, rows, rulesPage, share, units, withCaps, withRules, type Rule, type View } from "../rules";

const rule = (n: number): Rule => ({ kind: "mix", and_when: null, when: onStore("s00", false, units(n), share(100), "buttons"), mix: "m2" });
const OTHER: Rule = { kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" };

const up = (over: Partial<View["days"][number]>, view: Partial<View> = {}): Promise<Page> => rulesPage((v) => ({
  ...withCaps({ s00: 10 })(withRules([rule(1), rule(2), rule(3), OTHER], { job: v.cards[1]!.card, ...over })(v)),
  queued_on: null, queued_can: false, ...view,
}));
const whys = (p: Page): string[] => rows(p).map((r) => atRest(r)[4]!);
const on = (p: Page): number => rows(p).filter((r) => r.classList.contains("on")).length;

// the first rule that holds runs once the job is done, and those behind it are behind it
let p = await up({ holding: [1, 2, 3] });
const job = p.held.view!.cards[1]!.name;
assert.deepEqual(whys(p).slice(1), [`after ${job}`, "rule 2 first", "rule 2 first"]);
assert.equal(on(p), 0);

// one that can't run is passed over
p = await up({ holding: [1, 2, 3], passed: [1] });
assert.deepEqual(whys(p).slice(1), ["can't run", `after ${job}`, "rule 3 first"]);

// no rule holds, and an entry of Next can start: Next's turn, and otherwise says nothing
p = await up({ holding: [3] }, { queued_can: true });
assert.equal(whys(p)[3], "");
assert.equal(p.root.querySelector(".rule-next .tq-first")!.textContent, `after ${job}`);

// no entry can: otherwise
p = await up({ holding: [3] });
assert.equal(whys(p)[3], `after ${job}`);
assert.equal(on(p), 0);

// a job that a rule runs, or an entry of Next, was not tapped
p = await up({ holding: [1, 3], rule_on: 1 });
assert.equal(whys(p)[1], "on now");
assert.equal(on(p), 1);
const run = { kind: "run" as const, times: 1, before_rules: false, after_job: null, held: null, card: "cut", name: "Cut", left_s: null, work: 40, done_work: 10, kept_stores: [], lacks: [], laid: [] };
p = await up({ holding: [1, 3] }, { queued_on: 0, queued: [run] });
assert.equal(whys(p)[1], "");

// a tapped job that an entry of Next holds is finished first too, one that has the whole day among them
const climb = { kind: "tap" as const, held: null, card: "climb", name: "Climb", times: 1, before_rules: false, after_job: null, kept_stores: [], lacks: [], load_on: false, all_day: false, answered: false };
p = await up({ holding: [1, 3] }, { queued_on: 0, queued: [climb], queued_can: true });
assert.equal(whys(p)[1], `after ${p.held.view!.cards[1]!.name}`);

// with no other entry in Next, its turn is not after its own job: otherwise is
p = await up({ holding: [3] }, { queued_on: 0, queued: [climb], queued_can: true });
assert.equal(whys(p)[3], `after ${p.held.view!.cards[1]!.name}`);

// the mix for otherwise that no rule says is one too
p = await rulesPage((v) => ({ ...withRules([rule(1)], { job: v.cards[1]!.card, active: "m1" })(v), queued_on: null, queued_can: false }));
assert.deepEqual(whys(p), ["now 40", `after ${job}`]);
