// "+ Plan" in a mix's page: a mix picked, what it could be ended by and when each lands, and the pick put at the queue's end.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";

type Shown = Wire["Shown"];
const first = payload<Shown>("first_day").view;
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => { const n = p.root.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const texts = (p: Page, sel: string): string[] => all(p, sel).map((n) => n.textContent);
const press = async (p: Page, sel: string, at = 0): Promise<void> => { all(p, sel)[at]!.click(); await wait(5); };
const as = async (p: Page, change: (v: Wire["View"]) => Wire["View"]): Promise<void> => {
  p.held.take(changed({ kind: "view", view: first } as Shown, change));
  await wait();
};
const buttonShown = (p: Page): boolean => { const b = p.root.querySelector(".plan-open"); return b !== null && !b.hidden && !one(p, ".plan").hidden; };

const HOUR = 3600;
const paint = { store: "s01", name: "red paint" }, rope = { store: "s02", name: "rope" };
const goals: Wire["Preview"]["goals"] = [
  { until: { kind: "store", ...paint, level_units: 144_000_000 }, lands_at: first.at + 5 * HOUR },
  { until: { kind: "share", ...paint, share: 5000 }, lands_at: first.at + 6 * HOUR },
  { until: { kind: "share", ...paint, share: 10000 }, lands_at: first.at + 7 * HOUR },
  { until: { kind: "share", ...rope, share: 2500 }, lands_at: first.at + 8 * HOUR },
  { until: { kind: "skill", skill: "k1", name: "Painting", level: 5 }, lands_at: first.at + 9 * HOUR },
];
const TAP = { kind: "tap" as const, held: null, card: "c01", name: "Mend", times: 1, before_rules: false, after_job: null, kept_stores: [], lacks: [], load_on: false, all_day: false, answered: false };
const parts: Wire["Part"][] = [{ kind: "card", card: "c01", share: 5000, name: null, finished: false }];
const mixes: Wire["Mix"][] = [
  { mix: "m1", name: "Weekdays", retired: null, parts }, { mix: "m2", name: "Gone", retired: { id: "c01", name: "Mend", heir: { id: "c02", name: "Patch" } }, parts },
  { mix: "m3", name: "Sundays", retired: null, parts },
];
const start = (v: Wire["View"]): Wire["View"] => ({ ...v, mixes, queued: [TAP], queued_on: null });

const asked: unknown[] = [];
let answer = goals;
const open = async (change: (v: Wire["View"]) => Wire["View"] = start): Promise<Page> => {
  const p = await page(["first_day"], (s) => {
    s.preview = (request) => {
      asked.push(request.trying);
      return Promise.resolve({ ...payload<Wire["Preview"]>("preview"), goals: answer });
    };
  });
  await as(p, change);
  one(p, ".th-edit").click();
  await wait(5);
  asked.length = 0;
  return p;
};

// the button opens the mixes that haven't retired, and asking nothing yet
let p = await open();
assert.equal(one(p, ".plan-open").textContent, "Next mix");
await press(p, ".plan-open");
assert.equal(one(p, ".plan-title").textContent, "Next mix");
assert.equal(one(p, ".plan-sub").textContent, "Run until…");
assert.deepEqual(texts(p, ".plan-mix"), ["Weekdays", "Sundays"]);
assert.equal(asked.length, 0);
const focused = (): string => (document.activeElement as HTMLElement).textContent!;
assert.equal(focused(), "Weekdays");

// a mix picked: what would end it, each with when; a store's shares under it, and a store with shares alone is named
await press(p, ".plan-mix", 1);
assert.deepEqual(asked, [[{ kind: "run_mix", owner: "player", mix: "m3" }]]);
assert.equal(focused(), "red paint 40 5 hours");
assert.equal(one(p, ".plan-title").textContent, "Sundays until…");
assert.deepEqual(texts(p, ".plan-goal-name"), ["red paint 40", "Painting 5"]);
assert.deepEqual(texts(p, ".plan-time"), ["5 hours", "9 hours"]);
assert.deepEqual(texts(p, ".plan-or"), ["or until", "rope"]);
assert.deepEqual(texts(p, ".plan-share"), ["½", "full", "¼"]);
assert.deepEqual(all(p, ".plan-share").map((b) => b.getAttribute("aria-label")), ["red paint 50% full", "red paint 100% full", "rope 25% full"]);

// the pick goes to the queue's end with the whole list, without names, and the picker closes
const sent = (q: Page): unknown => q.server.asked.at(-1)?.action;
const kept = { kind: "tap", card: "c01", times: 1, before_rules: false };
const picks: [string, number, object][] = [
  [".plan-goal", 0, { kind: "store", store: "s01", level_units: 144_000_000 }],
  [".plan-share", 2, { kind: "share", store: "s02", share: 2500 }],
  [".plan-goal", 1, { kind: "skill", skill: "k1", level: 5 }],
];
for (const [sel, at, until] of picks) {
  p = await open();
  await press(p, ".plan-open");
  await press(p, ".plan-mix");
  await press(p, sel, at);
  assert.deepEqual(sent(p), { kind: "set_queue", queue: [kept, { kind: "mix", mix: "m1", until }], tapped: false });
  assert.equal(all(p, ".plan-goal").length, 0, "the picker stayed up");
  await as(p, start);   // the answer's own view has too few mixes for the button
  assert.ok(buttonShown(p));
}

// no goal that lands: the heading alone
answer = [];
p = await open();
await press(p, ".plan-open");
await press(p, ".plan-mix");
assert.equal(one(p, ".plan-title").textContent, "Weekdays until…");
assert.equal(all(p, ".plan-goal, .plan-share, .plan-mix, .plan-sub").length, 0);
await press(p, ".plan-close");
assert.equal(all(p, ".plan-title").length, 0);
assert.ok(buttonShown(p));
answer = goals;

// not with one mix: it comes with the second
p = await open((v) => ({ ...start(v), mixes: [mixes[0]!, mixes[1]!] }));
assert.ok(!buttonShown(p));

// there with an empty queue; not with no mix to pick, and gone once the opening ends, the picker too
p = await open((v) => ({ ...start(v), queued: [] }));
assert.ok(buttonShown(p));
await as(p, (v) => ({ ...start(v), mixes: [mixes[1]!] }));
assert.ok(!buttonShown(p));
await as(p, start);
await press(p, ".plan-open");
await as(p, (v) => ({ ...start(v), opened: null }));
assert.equal(one(p, ".plan").hidden, true);
