// A change to the day's rules shows as it is made (SC75): one request at a time, the newest list waiting, and put back to the server's
// when a change isn't taken. The server here answers only when the test says.
import assert from "node:assert/strict";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { wait, type Page } from "../page";
import { atRest, nudge, onStore, open, press, reads, rows, rulesPage, share, units, withCaps, withRules, type Rule, type View } from "./rules";
import { handleOf, step } from "../press/handle";

type Body = Parameters<Page["server"]["act"]>[0];
type Reply = Awaited<ReturnType<Page["server"]["act"]>>;

const rule = (n: number): Rule => ({ kind: "mix", and_when: null, when: onStore("s00", false, units(n), share(100), "buttons"), mix: "m2" });
const OTHER: Rule = { kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" };
const FOUR = [rule(1), rule(2), rule(3), rule(4), OTHER];

async function slow(change: (v: View) => View = (v) => v) {
  const p = await rulesPage((v) => change(withCaps({ s00: 10 })(withRules(FOUR, { rule_on: 0 })(v))));
  const act = p.server.act.bind(p.server);
  const asked: Body[] = [];
  let pending: { ok(r: Reply): void; no(e: Error): void; body: Body } | null = null;
  p.server.act = (body) => new Promise((ok, no) => {
    assert.equal(pending, null, "one at a time");
    asked.push(body);
    pending = { ok, no, body };
  });
  const take = (): NonNullable<typeof pending> => { const got = pending!; pending = null; return got; };
  return {
    p, asked,
    answer: async () => { await wait(0); const { ok, body } = take(); ok(await act(body)); await wait(5); },
    refuse: async () => { await wait(0); take().ok({ kind: "refused", why: "busy", blocked: null, cannot_go: [], view: null }); await wait(5); },
    lose: async () => { await wait(0); take().no(new Error("no network")); await wait(5); },
  };
}

/** Each rule on the store, top to bottom, by the amount it comes on at. */
const order = (p: Page): string[] => rows(p).slice(0, -1).map((r) => (r.classList.contains("open") ? reads(r, "at")[0]! : atRest(r)[2]!.split(" ")[1]!));
const onAt = (p: Page): number[] => rows(p).flatMap((r, i) => (r.classList.contains("on") ? [i] : []));
const sentOrder = (body: Body): number[] => (body.action as { rules: Rule[] }).rules.flatMap((r) => (r.when.kind === "store" ? [(r.when.comes_on as { units: number }).units / 3_600_000] : []));
const part = (p: Page, n: number, selector: string): FakeEl => rows(p)[n]!.querySelector(selector)!;
const why = (p: Page): string => p.root.querySelector(".mix-rules > .refused")!.textContent;
const place = (p: Page): string => p.root.querySelector(".rule-place")?.textContent ?? "";
/** Opens the first rule and taps its Move down, following it. */
function down(p: Page, times: number): void {
  if (!rows(p).some((r) => r.classList.contains("open"))) open(rows(p)[0]!);
  for (let i = 0; i < times; i++) step(rows(p).find((r) => r.classList.contains("open"))!, 1);
}

// three quick taps are three places at once, in two requests. The mark of the rule that is on goes with it
let s = await slow();
open(rows(s.p)[0]!);
const moving = rows(s.p)[0]!;
down(s.p, 3);
assert.deepEqual([order(s.p), onAt(s.p)], [["2", "3", "4", "1"], [3]]);
assert.equal(fakeDocument.activeElement, handleOf(moving));
assert.equal(place(s.p), "", "not said while it moves");
await s.answer();
assert.deepEqual([order(s.p), place(s.p)], [["2", "3", "4", "1"], ""], "the first answer doesn't undo the other two");
await s.answer();
assert.deepEqual(s.asked.map(sentOrder), [[2, 1, 3, 4], [2, 3, 4, 1]]);
assert.deepEqual([order(s.p), place(s.p)], [["2", "3", "4", "1"], "4 of 4"]);

// refused: the list goes back to the server's and says why, and what was waiting is not sent
s = await slow();
down(s.p, 3);
await s.refuse();
assert.deepEqual([order(s.p), onAt(s.p), s.asked.length, place(s.p)], [["1", "2", "3", "4"], [0], 1, ""]);
assert.equal(why(s.p) === "", false);

// no answer: the same, and the next tap is made and sent
s = await slow();
down(s.p, 2);
await s.lose();
assert.deepEqual([order(s.p), s.asked.length], [["1", "2", "3", "4"], 1]);
assert.equal(why(s.p), "The game didn't answer. What you did may not have been saved.");
down(s.p, 1);
await s.answer();
assert.deepEqual([order(s.p), why(s.p)], [["2", "1", "3", "4"], ""]);

// a view that comes in between doesn't undo it, and what waits is counted from that view
s = await slow();
down(s.p, 2);
s.p.held.take({ kind: "view", view: { ...s.p.held.view!, actions: s.p.held.view!.actions } });
await wait(5);
assert.deepEqual(order(s.p), ["2", "3", "1", "4"]);
await s.answer();
await s.answer();
assert.equal(s.asked[1]!.after, s.asked[0]!.after + 1);

// the page isn't told the answer while a finger is down: the list stays, and the next change is counted from the answer
s = await slow();
const untold: (() => void)[] = [];
s.p.held.tellWhen = (run) => { untold.push(run); };
down(s.p, 1);
await s.answer();
assert.deepEqual(order(s.p), ["2", "1", "3", "4"]);
down(s.p, 1);
await wait(0);
assert.deepEqual([order(s.p), s.asked[1]!.after], [["2", "3", "1", "4"], s.asked[0]!.after + 1]);
await s.answer();
untold.at(-1)!();
assert.deepEqual(order(s.p), ["2", "3", "1", "4"]);

// delete, then move: the second request has both
s = await slow();
open(rows(s.p)[1]!);
press(part(s.p, 1, ".rule-out"));
assert.deepEqual(order(s.p), ["1", "3", "4"]);
down(s.p, 1);
assert.deepEqual([order(s.p), onAt(s.p)], [["3", "1", "4"], [1]]);
await s.answer();
await s.answer();
assert.deepEqual(s.asked.map(sentOrder), [[1, 3, 4], [3, 1, 4]]);

// another day is turned to while one is out: its list is its own, and what waited for the first is still sent
s = await slow();
down(s.p, 2);
s.p.root.querySelector(".mix-person-pick, .pick-button")!.click();
s.p.root.querySelectorAll(".pick-option")[1]!.click();
assert.equal(rows(s.p).length, 1, "their day has no rules but otherwise");
await s.answer();
await s.answer();
assert.deepEqual([rows(s.p).length, s.asked.map(sentOrder)[1]], [1, [2, 3, 1, 4]]);
assert.equal(place(s.p), "");

// ten steps of a mark are read at once and take two requests; steps that end where the first did take one
for (const [last, requests] of [[2, 2], [1, 1]] as const) {
  s = await slow();
  open(rows(s.p)[3]!);
  for (let i = 0; i < 5; i++) nudge(rows(s.p)[3]!, "at", "more");
  for (let i = 0; i < 5; i++) nudge(rows(s.p)[3]!, "at", "less");
  for (let i = 0; i < last; i++) nudge(rows(s.p)[3]!, "at", "more");
  assert.equal(reads(rows(s.p)[3]!, "at")[0], String(4 + last));
  for (let i = 0; i < requests; i++) await s.answer();
  assert.deepEqual([s.asked.length, sentOrder(s.asked[requests - 1]!)], [requests, [1, 2, 3, requests === 2 ? 6 : 5]]);
}

// the mix for otherwise, picked while a change is out, is not thrown away
s = await slow((v) => ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, rules: FOUR.slice(0, 4), rule_on: null })) }));
down(s.p, 1);
open(rows(s.p)[4]!);
press(part(s.p, 4, ".rule-use"));
press(rows(s.p)[4]!.querySelectorAll(".mix-tile").find((t) => t.getAttribute("data-value") === "mix m2")!);
assert.equal(part(s.p, 4, ".rule-use").getAttribute("data-value"), "mix m2");
await s.answer();
await s.answer();
assert.deepEqual(s.asked.map((a) => a.action.kind), ["set_rules", "run_mix"]);

// And, its side and its mark, each picked while the one before is out, are all in what is sent last
s = await slow();
open(rows(s.p)[3]!);
const pickAnd = (value: string): void => {
  press(part(s.p, 3, ".rule-and"));
  press(part(s.p, 3, ".rule-and").parentNode!.querySelectorAll(".mix-tile").find((t) => t.getAttribute("data-value") === value)!);
};
pickAnd("store s01");
press(rows(s.p)[3]!.querySelectorAll(".rule-over")[1]!);
nudge(rows(s.p)[3]!.querySelectorAll(".rule-range")[1]!, "at", "less");
await s.answer();
await s.answer();
const second = (s.asked[1]!.action as { rules: Rule[] }).rules[3]!.and_when!;
assert.ok(second.kind === "store" && second.over, "the side is kept");
assert.deepEqual(second.comes_on, { kind: "share", share: 9500 });
assert.equal(rows(s.p)[3]!.querySelector(".rule-and")!.getAttribute("data-value"), "store s01");
