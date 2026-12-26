// A rule that waits on two things (SC75): And under When, what it keeps through every change, where each "until" starts, and its row.
import assert from "node:assert/strict";
import type { FakeEl } from "../../../fake-dom";
import type { Page } from "../../page";
import { all, atRest, nudge, offered, onScreen, onStore, open, pick, picked, press, reads, rows, rulesPage, sent, share, type, unit, withCaps, withRules,
  type Rule, type View } from "../rules";

const OTHER: Rule = { kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" };
const NEEDS: View["rule_needs"] = [
  { need: "n01", name: "damp", met_by: [{ id: "c02", name: "Job two" }] },
  { need: "n02", name: "cold", met_by: [] },
];
/** c01 and c03 make the first store, and c03 the second as well. */
const world = (rules: Rule[] = [OTHER], caps = { s00: 100, s01: 100 }) => (v: View): View => withCaps(caps)({
  ...withRules(rules)(v), rule_needs: NEEDS,
  cards: v.cards.map((c) => ({ ...c, queue_as: c.queue_as ?? "tap" as const, gives: (c.card === "c01" ? ["s00"] : c.card === "c03" ? ["s00", "s01"] : []).map((id) => ({ id, name: id })) })),
});
const make = (p: Page): FakeEl => {
  press(p.root.querySelector(".rule-make")!);
  return rows(p).find((r) => r.classList.contains("open"))!;
};
const opened = (p: Page): FakeEl => rows(p).find((r) => r.classList.contains("open"))!;
/** The first thing's marks, or the second's. */
const of = (row: FakeEl, n: 0 | 1): FakeEl => row.querySelectorAll(".rule-range")[n]!;
const side = (row: FakeEl, n: 0 | 1, which: "under" | "over"): void => { press(row.querySelectorAll(`.rule-${which}`)[n]!); };
const marks = (row: FakeEl, n: 0 | 1): string[] => [reads(of(row, n), "at")[1]!, reads(of(row, n), "until")[1]!];
/** A mark kept as a percent, typed. */
function set(row: FakeEl, n: 0 | 1, which: "at" | "until", percent: string): void {
  if (reads(of(row, n), which)[2] !== "share") unit(of(row, n), which, "share");
  type(of(row, n), which, percent);
}
const add = (p: Page, row: FakeEl): Promise<unknown[]> => sent(p, () => { press(row.querySelector(".rule-add")!); });
const under = (store: string, at: number, until: number) => onStore(store, false, share(at), share(until));
const over = (store: string, at: number, until: number) => onStore(store, true, share(at), share(until));

// And stands once something is picked for When, at nothing else, and offers When's list without what When has
let p = await rulesPage(world());
let row = make(p);
const and = (): boolean => onScreen(row.querySelector(".rule-and")!);
assert.equal(and(), false, "no And before When");
pick(row, "when", "store s00");
assert.deepEqual([and(), picked(row, "and"), row.querySelector(".rule-and")!.textContent], [true, "", "Nothing else"]);
assert.deepEqual(offered(row, "and"), ["", ...offered(row, "when").filter((v) => v !== "store s00")]);
assert.equal(onScreen(of(row, 1)), false, "no marks before a store");

// the jobs that fit either, those that fit both first
assert.deepEqual(offered(row, "use").slice(0, 2), ["tap c01", "tap c03"]);
pick(row, "and", "store s01");
assert.deepEqual(offered(row, "use").slice(0, 2), ["tap c03", "tap c01"]);
pick(row, "and", "need n01");
assert.deepEqual(offered(row, "use").slice(0, 3).sort(), ["tap c01", "tap c02", "tap c03"]);
// a season with a need beside it can still tap a job; a season alone can't
pick(row, "use", "tap c02");
pick(row, "when", "season dry");
assert.equal(picked(row, "use"), "tap c02");
pick(row, "and", "");
assert.equal(picked(row, "use"), "");
// the second becomes the first: nothing else again
pick(row, "and", "need n01");
pick(row, "when", "need n01");
assert.equal(picked(row, "and"), "");

// the owner's rule, with "until" never touched, in both orders of the two things: at or over 50 until 40, under 10 until 20
const owners = async (catchFirst: boolean): Promise<unknown[]> => {
  // the opening's own limits, 6 and 4, where one thing is more than the ten points
  const page = await rulesPage(world([OTHER], { s00: 6, s01: 4 }));
  const made = make(page);
  if (catchFirst) {
    pick(made, "when", "store s00");
    side(made, 0, "over");
    pick(made, "and", "store s01");
    assert.deepEqual(marks(made, 0), ["100%", "90%"], "the first one's until comes close when the second is picked");
    set(made, 0, "at", "50");
    set(made, 1, "at", "10");
  } else {
    pick(made, "when", "store s01");
    set(made, 0, "at", "10");
    assert.deepEqual(marks(made, 0), ["10%", "100%"], "one thing keeps today's");
    pick(made, "and", "store s00");
    side(made, 1, "over");
    set(made, 1, "at", "50");
  }
  pick(made, "use", "tap c01");
  return add(page, made);
};
const caught = over("s00", 50, 40), smoked = under("s01", 10, 20);
assert.deepEqual(await owners(true), all([{ kind: "tap", when: caught, and_when: smoked, card: "c01", name: null }, OTHER]));
assert.deepEqual(await owners(false), all([{ kind: "tap", when: smoked, and_when: caught, card: "c01", name: null }, OTHER]));

// "until" goes with the start mark until the player sets it, and then stays; taking And away changes no mark
p = await rulesPage(world());
row = make(p);
pick(row, "when", "store s00");
pick(row, "and", "store s01");
set(row, 1, "at", "30");
assert.deepEqual(marks(row, 1), ["30%", "40%"]);
nudge(of(row, 1), "at", "more");
assert.deepEqual(marks(row, 1), ["35%", "45%"]);
set(row, 1, "until", "100");
set(row, 1, "at", "20");
assert.deepEqual(marks(row, 1), ["20%", "100%"], "the player's own, though it is the one-thing default");
const firstWas = marks(row, 0);
pick(row, "and", "");
assert.deepEqual(marks(row, 0), firstWas);

// a saved rule whose "until" stands at the old default counts as never set; one that doesn't keeps it
const saved = (until: number): Rule => ({ kind: "mix", and_when: null, when: onStore("s00", false, share(10), share(until)), mix: "m1" });
for (const [until, then] of [[100, "20%"], [60, "60%"]] as const) {
  p = await rulesPage(world([saved(until), OTHER]));
  row = rows(p)[0]!;
  open(row);
  assert.deepEqual(marks(row, 0), ["10%", `${until}%`], "nothing changes in a rule that nobody edits");
  pick(row, "and", "need n01");
  assert.deepEqual(marks(row, 0), ["10%", then]);
}

// a store with no limit: a tenth of the number past it, and one thing at least
p = await rulesPage((v) => withCaps({ s00: null })(world()(v)));
row = make(p);
pick(row, "when", "store s00");
pick(row, "and", "need n01");
type(of(row, 0), "at", "40");
assert.deepEqual([reads(of(row, 0), "at")[0], reads(of(row, 0), "until")[0]], ["40", "44"]);
type(of(row, 0), "at", "3");
assert.equal(reads(of(row, 0), "until")[0], "4");

// both conditions stay through an edit of the mix, of When, of And, a move down and up, and a reload
const two: Rule = { kind: "mix", and_when: under("s01", 10, 20), when: over("s00", 50, 40), mix: "m1" };
const wet: Rule = { kind: "mix", and_when: null, when: { kind: "season", season_id: "dry", name: "The dry weeks" }, mix: "m1" };
p = await rulesPage(world([two, wet, OTHER]));
const last = async (doing: () => void): Promise<Rule[]> => (await sent(p, doing) as { rules: Rule[] }[]).at(-1)!.rules;
const nameless = (r: Rule): Rule => (r.when.kind === "otherwise" ? r : { ...r, when: { ...r.when, name: null } });
open(rows(p)[0]!);
let got = await last(() => { pick(opened(p), "use", "mix m2"); });
assert.deepEqual(got[0], { ...two, mix: "m2" });
got = await last(() => { pick(opened(p), "when", "store s02"); });
assert.deepEqual([got[0]!.when.kind === "store" && got[0]!.when.store, got[0]!.and_when], ["s02", two.and_when]);
got = await last(() => { pick(opened(p), "and", "need n01"); });
assert.deepEqual(got[0]!.and_when, { kind: "need", need: "n01", name: null });
got = await last(() => { press(opened(p).querySelector(".queue-down")!); });
assert.deepEqual([got[0], got[1]!.and_when], [nameless(wet), { kind: "need", need: "n01", name: null }]);
got = await last(() => { press(opened(p).querySelector(".queue-up")!); });
assert.deepEqual(got[0]!.and_when, { kind: "need", need: "n01", name: null });
p = await rulesPage(world(got));
row = rows(p)[0]!;
open(row);
assert.deepEqual([picked(row, "when"), picked(row, "and")], ["store s02", "need n01"]);

// at rest the second stands under the first with "and" before it, and the reason names the first of the two that doesn't hold
const names = (v: View): View => ({
  ...world([{ ...two, when: { ...two.when, name: "buttons" } as Rule["when"], and_when: { kind: "need", need: "n02", name: "cold" } }, OTHER])(v),
});
for (const [waits, why] of [[[], /^buttons now \d+%$/], [[0], /^not cold$/]] as const) {
  p = await rulesPage((v) => { const w = names(v); return { ...w, days: w.days.map((d, i) => (i ? d : { ...d, and_waits: [...waits] })) }; });
  row = rows(p)[0]!;
  assert.deepEqual(atRest(row).slice(1, 3), ["buttons", "at or over 50% until 40%"]);
  assert.equal(row.querySelector(".rule-also")!.textContent, "and cold");
  assert.ok(why.test(atRest(row)[4]!), atRest(row)[4]);
}
// a mark moved while the list is the page's own keeps each reason with its rule
p = await rulesPage((v) => { const w = names(v); return { ...w, days: w.days.map((d, i) => (i ? d : { ...d, rules: [d.rules[0]!, wet, OTHER], and_waits: [0] })) }; });
p.server.act = () => new Promise(() => {});
const wetWhy = atRest(rows(p)[1]!)[4];
open(rows(p)[0]!);
press(opened(p).querySelector(".queue-down")!);
assert.equal(atRest(rows(p)[0]!)[4], wetWhy);
press(opened(p).querySelector(".rule-close")!);
assert.equal(atRest(rows(p)[1]!)[4], "not cold");
