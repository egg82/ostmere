// A phone's strip (SC78): what is being done and its bar, which is no button, then the mix and Next, each of which opens a
// sheet upward. The same button, the shade or a choice shuts it, and one is open at a time.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { UPRIGHT } from "../../../src/ui/layout";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page, } from "../page";

const base = payload<Wire["Shown"]>("first_day").view;
const [one, two] = base.cards as [Wire["Card"], Wire["Card"]];
const part = (card: string, share: number) => ({ kind: "card" as const, card, share, name: base.cards.find((c) => c.card === card)!.name, finished: false });
const main = { mix: "m", name: "Main", parts: [part(one.card, 6000), part(two.card, 4000)], retired: null };
const night = { ...main, mix: "n", name: "Night" };
const day = { ...base.days[0]!, active: "m", running: "m" };
const half = (done: number): NonNullable<typeof one.progress> => ({ since: base.at, done_ms: done, gain_ms: 1000, whole_ms: 40000 });
const cards = [{ ...one, work: 40, ready_at: base.at + 30, progress: half(10000) }, { ...two, work: 40, ready_at: base.at + 10, progress: half(30000) }, ...base.cards.slice(2)];

const asked: unknown[] = [];
const up = (change: Partial<Wire["View"]>): Promise<Page> => page(["first_day"], (server) => {
  Object.assign(window, { matchMedia: (q: string) => ({ matches: q === UPRIGHT, addEventListener: () => undefined }) });
  const got = payload<Wire["Shown"]>("first_day"), sent = { ...got, view: { ...got.view, mixes: [main, night], days: [day], cards, queued: [], queued_on: null, ...change } };
  server.open = () => Promise.resolve(sent);
  server.act = (a) => { asked.push(a); return Promise.resolve(sent as Wire["Shown"]); };
});
const at = (p: Page, selector: string): FakeEl => p.root.querySelector(selector)!;

const press = async (node: FakeEl): Promise<void> => { node.dispatchEvent(new FakeEvent("click", { detail: 1 })); await wait(10); };
const TAP = { kind: "tap" as const, held: null, card: one.card, times: 1, before_rules: false, after_job: null, name: one.name, kept_stores: [], lacks: [], load_on: false, all_day: false, answered: false };
let p = await up({ queued: [TAP] });
const open = (): boolean[] => [".th-mix", ".th-next"].map((s) => at(p, s).getAttribute("aria-expanded") === "true");
assert.equal(p.root.querySelectorAll(".work-page .th").length, 1, "the phone's strip stands for the wide head");
assert.equal(at(p, ".th-job").textContent, two.name);   // the first to end
assert.equal(at(p, ".th-bar").children[0]!.style.width, "75%");
assert.equal(at(p, ".th-now").tagName, "div", "what is being done is not a button");
assert.deepEqual([at(p, ".th-mix .th-name").textContent, at(p, ".th-next .th-name").textContent], ["Main", "Next 1"]);

// one sheet at a time; the same button and the shade shut it
assert.deepEqual(open(), [false, false]);
await press(at(p, ".th-mix"));
assert.deepEqual(open(), [true, false]);
await press(at(p, ".th-next"));
assert.deepEqual(open(), [false, true]);
await press(at(p, ".th-next"));
assert.deepEqual(open(), [false, false], "the same button shuts it");
await press(at(p, ".th-mix"));
await press(p.root.querySelectorAll(".th-foot .tq-shade")[0]!);
assert.deepEqual(open(), [false, false], "the shade shuts it");

// the list stays open while the page is drawn again, and a choice shuts it and puts the mix to work
await press(at(p, ".th-mix"));
p.held.take({ kind: "view", view: { ...payload<Wire["Shown"]>("first_day").view, mixes: [main, night], days: [day], cards, queued: [TAP], queued_on: null, actions: 900 } });
await wait(10);
assert.deepEqual(open(), [true, false]);
await press(p.root.querySelectorAll(".th-foot .tq-pick")[1]!);
assert.deepEqual(open(), [false, false]);
assert.ok(JSON.stringify(asked).includes(JSON.stringify({ kind: "run_mix", owner: day.owner, mix: "n" })), JSON.stringify(asked));

// nothing queued: Next is there only for what "Next mix" can do, which takes two mixes
p = await up({});
assert.equal(at(p, ".th-next").hidden, false, "two mixes: Next mix can");
assert.equal(at(p, ".th-next .th-name").textContent, "Next");
p = await up({ mixes: [main] });
assert.equal(at(p, ".th-next").hidden, true, "nothing queued and one mix");
p = await up({ mixes: [main], queued: [TAP] });
assert.equal(at(p, ".th-next").hidden, false, "something queued");

// the job under way is what the strip says; with none, how much of the day nothing can take (SC43)
p = await up({ bar: { claims: [], hands: null, idle: 5960, empty: [one.card] } });
assert.equal(at(p, ".th-job").textContent, two.name);
p = await up({ cards: [], bar: { claims: [], hands: null, idle: 5960, empty: [one.card] } });
assert.equal(at(p, ".th-job").textContent, "idle 60%");

// with no mix yet the way to the first is in the strip
p = await up({ mixes: [], days: [{ ...day, active: null, running: null }] });
assert.ok(at(p, ".th-mix").hidden && !at(p, ".th-foot .to-day").hidden);
await press(at(p, ".th-foot .to-day"));
assert.ok(at(p, ".mix-page"));
