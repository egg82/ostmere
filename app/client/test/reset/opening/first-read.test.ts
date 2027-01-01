// The first minutes read in seconds, start in one tap, and show new work before what is over.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { span } from "../../../src/reset/shell/clock";
import type { FakeEl } from "../../fake-dom";
import { changed, openSheetOf, page, payload, wait, type Page } from "../page";

type View = Wire["View"];
type Card = Wire["Card"];
const base = payload<Wire["Shown"]>("thirty_cards").view;
const plain: Card = {
  ...base.cards[0]!, changes: [], group: "could_start", matters: "nothing", price: [], stages: [], stage: 1, work: 3, one_tap: "start", blocked: null,
  queue_as: "tap", opens_at: null, ready_at: null, back_at: null, out: [], settings: [], most: 0, least: 0, nobody_on: false, count: null,
};
const opening = { open_parts: [], open_skills: [] };
const line = (id: string): Wire["Ended"]["lines"][number] => ({ voice: "telling", person: null, name: null, face: null, struck: false, tap: null, links: [], leads: null, line: id, text: `said ${id}` });
const ended = (card: string, id: string): Wire["Ended"] => ({ card, name: `the ${card}`, result: null, lines: [line(id)], hurts: [], brought: [], left_undone: false, replaced: false, at: 0, unheard: false });
const at = (cards: Partial<Card>[], more: Partial<View> = {}): View =>
  ({ ...base, opened: opening, days: [], mixes: [], queued: [], queued_on: null, ended: [], notes: [], cards: cards.map((c, i) => ({ ...plain, card: `x${i}`, name: `card ${i}`, ...c })), ...more });
const up = (v: View): Promise<Page> => page(["thirty_cards"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), () => v); });
const row = (p: Page, id: string): FakeEl => p.root.querySelectorAll(".work-card").find((c) => c.querySelector(".card-more")?.dataset["card"] === id)!;
const go = (p: Page, id: string): FakeEl => row(p, id).querySelector(".card-tap")!;
const fact = (p: Page, id: string): string => row(p, id).querySelector(".card-foot")!.textContent;

assert.deepEqual([0, 1, 3, 59, 60, 90].map(span), ["1s", "1s", "3s", "59s", "1 minute", "2 minutes"]);

let clock = 0;
Object.defineProperty(performance, "now", { value: () => clock, configurable: true });   // other files leave it standing still
let p = await up(at([{ matters: "time_left", ready_at: base.at + 3, progress: { since: base.at, done_ms: 3000, gain_ms: 1000, whole_ms: 6000 }, one_tap: null, group: "under_way" }, {}]));
assert.equal(fact(p, "x0"), "3s");
assert.ok(row(p, "x0").querySelector(".card-fill"));
assert.equal(row(p, "x1").querySelector(".card-fill"), null, "nothing is under way on it");
clock += 1100;
await wait(1100);
assert.equal(fact(p, "x0"), "2s", "the seconds go by without a new view");
row(p, "x1").querySelector(".card-more")!.click();
assert.equal(openSheetOf(p).querySelector(".price-row.work")!.textContent, "3s", "not nought hours");

p = await up(at([{ queue_as: "run", one_tap: null, work: 5, progress: { since: base.at, done_ms: 1000, gain_ms: 1000, whole_ms: 5000 } }], { queued: [{ kind: "run", times: 1, before_rules: false, after_job: null, card: "x0", name: "card 0", done_work: 1, left_s: null, work: 5, held: null, kept_stores: [], lacks: [] }], queued_on: 0 }));
assert.equal(fact(p, "x0"), "4s", "a line of the mix under way counts down on its card");
assert.ok(row(p, "x0").classList.contains("running"));

p = await up(at([{}, { most: 2 }, { blocked: { reason: null, unmet: [], halves: [], short: [{ store: "s", name: "s", one: null, units: 1 }], waits_for: [], unfelt: null } }]));
assert.deepEqual(["x0", "x1", "x2"].map((id) => row(p, id).classList.contains("ready")), [true, true, false], "one that is short can't be tapped to start");
go(p, "x0").click();
await wait();
assert.deepEqual(p.server.asked.map((a) => a.action), [{ kind: "send", card: "x0", person_ids: [] }]);
p = await up(at([{}]));
row(p, "x0").querySelector(".card-more")!.click();
assert.equal(openSheetOf(p).querySelector(".card-body")!.hidden, false, "its mark opens it");
p = await up(at([{}], { opened: null }));
go(p, "x0").click();
await wait();
assert.equal(p.server.asked.length, 1, "after the opening a tap starts it as well");

/** What the strip and the cards say. */
const read = (): string[] => [".strip", ".work-page"].map((sel) => p.root.querySelector(sel)!).filter((n) => !n.hidden).flatMap((n) => n.querySelectorAll(".said").map((l) => l.dataset["line"]!));
p = await up(at([{ changes: ["first_shown"] }, { changes: ["first_shown"] }]));
const count = (): string => p.root.querySelectorAll(".tab").find((t) => t.dataset["tab"] === "work")!.querySelector(".tab-new")!.textContent;
assert.equal(count(), "2 New");
p.held.take({ kind: "view", view: at([{ changes: ["first_shown"] }]) } as Wire["Shown"]);
assert.equal(count(), "1 New", "a card that has gone isn't news");

p = await up(at([{}], { ended: [ended("x0", "a")] }));
assert.deepEqual(read(), ["a"]);
p.held.take({ kind: "view", view: at([{}], { ended: [ended("x0", "a"), ended("gone", "b")] }) } as Wire["Shown"]);
assert.deepEqual(read(), ["a", "b"], "the newest is last");
assert.equal(p.root.querySelectorAll(".gone-name").length, 0);
const scene = payload<Wire["Shown"]>("scene_day").view.scene;
const two = [ended("x0", "a"), ended("gone", "b")];
const after = { kind: "view", view: at([{}], { ended: two }) } as Wire["Shown"];
p.server.act = () => Promise.resolve(after);
p.held.take({ kind: "view", view: at([{}], { scene, ended: two }) } as Wire["Shown"]);
assert.equal(p.root.querySelector(".work-page"), null, "a scene is up");
p.held.take(after);
await wait(80);
for (let i = 0; i < 60 && !p.root.querySelector(".work-page"); i++) { p.root.querySelector(".main-button")?.click(); await wait(5); }
assert.deepEqual(read(), ["a", "b"], "each once, after a scene too");
p.held.take({ kind: "view", view: at([{}], { opened: null, ended: [ended("x0", "a"), ended("gone", "b"), ended("gone", "c")] }) } as Wire["Shown"]);
assert.deepEqual(read(), [], "the strip is the opening's in one column, and nothing says again what was heard");

p = await up(at([{ group: null, changes: ["first_shown"] }]));
assert.ok(row(p, "x0").classList.contains("marked"), "new work at a place is on the first page, and marked");
assert.equal(p.root.querySelectorAll(".to-place").length, 0);
p = await up(at([{ group: null }], { opened: null }));
assert.equal(row(p, "x0"), undefined);
