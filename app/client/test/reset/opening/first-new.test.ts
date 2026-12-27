// In the opening New goes from a card that was started or opened, a card says how many of its stages are done, and an empty day stands under the work.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";

type View = Wire["View"];
type Card = Wire["Card"];
const base = payload<Wire["Shown"]>("thirty_cards").view;
const plain: Card = {
  ...base.cards[0]!, changes: ["first_shown"], group: "changed", matters: "nothing", price: [], stages: [], stage: 1, work: 3, one_tap: "start", blocked: null,
  queue_as: "tap", opens_at: null, ready_at: null, back_at: null, out: [], settings: [], most: 0, least: 0, nobody_on: false, count: null,
};
const at = (cards: Partial<Card>[], more: Partial<View> = {}): View =>
  ({ ...base, opened: { open_parts: ["mix"], open_skills: [] }, days: [], mixes: [], queued: [], queued_on: null, ended: [], notes: [], cards: cards.map((c, i) => ({ ...plain, card: `x${i}`, name: `card ${i}`, ...c })), ...more });
const up = (v: View): Promise<Page> => page(["thirty_cards"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), () => v); });
const row = (p: Page, id: string): FakeEl => p.root.querySelectorAll(".work-card").find((c) => c.querySelector(".card-more")?.dataset["card"] === id)!;
const news = (p: Page): boolean[] => ["x0", "x1"].map((id) => row(p, id).classList.contains("marked"));
const send = (p: Page, view: View): void => { p.held.take({ kind: "view", view } as Wire["Shown"]); };
const count = (p: Page): string => p.root.querySelectorAll(".tab").find((t) => t.dataset["tab"] === "work")!.querySelector(".tab-new")!.textContent;

let p = await up(at([{}, {}]));
assert.deepEqual(news(p), [true, true]);
const order = (): string[] => p.root.querySelectorAll(".card-more").map((h) => h.dataset["card"]!);
const was = order();
row(p, "x0").querySelector(".card-tap")!.click();
await wait();
send(p, at([{}, {}]));
assert.deepEqual(news(p), [false, true], "started");
assert.equal(row(p, "x0").classList.contains("marked"), false);
assert.deepEqual(order(), was, "no card moves under the finger for it");
assert.equal(count(p), "1 New");
row(p, "x1").querySelector(".card-more")!.click();
assert.deepEqual(news(p), [false, false], "opened");

p = await up(at([{}], { opened: null }));
row(p, "x0").querySelector(".card-more")!.click();
send(p, at([{}], { opened: null }));
assert.ok(row(p, "x0").classList.contains("marked"), "after the opening it stays for the visit");

const stages: Card["stages"] = [1, 2, 3].map((n) => ({ ...base.cards.find((c) => c.stages.length > 0)!.stages[0]!, stage: n, done: n < 2 }));
const said = (): string | undefined => row(p, "x0").querySelector(".card-count")?.textContent;
p = await up(at([{ stages, stage: 2, changes: ["new_stage"] }]));
assert.equal(said(), "1 / 3");
assert.equal(row(p, "x0").querySelector(".part-new"), null, "the player's own next stage isn't news");
assert.equal(count(p), "");
p = await up(at([{ stages, stage: 2, changes: [] }], { opened: null }));
assert.equal(said(), "1 / 3", "the stages are counted on the tile after the opening too");
// a need that was met has gone from the tile: with nothing else asked for, the corner's mark is the one, and says so
p = await up(at([{ changes: ["need_met"] }], { opened: null }));
assert.equal(row(p, "x0").querySelector(".card-needs .part-new"), null, "no second mark");
assert.equal(row(p, "x0").querySelector(".new-dot")!.textContent, "Can go on now");
p = await up(at([{ changes: ["need_met"], price: [{ store: "s", name: "stones", need_units: 1000, have_units: 0 } as Card["price"][number]] }], { opened: null }));
assert.equal(row(p, "x0").querySelector(".card-needs > .part-new")?.textContent, "Can go on now", "beside what it still asks for, it is marked too");
assert.equal(row(p, "x0").querySelector(".new-dot")!.textContent, "");
// with no count, the mark stands in the name and wraps with its last word
p = await up(at([{ changes: ["new_stage"] }], { opened: null }));
assert.equal(row(p, "x0").querySelector(".card-title > .part-new")?.textContent, "New stage");
assert.equal(said(), "");

const busy: Card["blocked"] = { reason: "not now", unmet: [], halves: [], short: [], waits_for: [], unfelt: null };
const line: Partial<Card> = { changes: [], group: null, queue_as: "run", one_tap: null, work: 6 };
const under: Partial<View> = { queued: [{ kind: "run", times: 1, before_rules: false, after_job: null, card: "x0", name: "card 0", done_work: 0, left_s: null, work: 5, held: null, kept_stores: [], lacks: [] }], queued_on: 0 };
const start = (id: string): FakeEl => row(p, id).querySelector(".card-tap")!;
const raised = (id: string): boolean => row(p, id).classList.contains("ready");
const fact = (id: string): string | undefined => row(p, id).querySelector(".card-foot")?.textContent;
p = await up(at([{ ...line, work: 5 }, { ...line, blocked: busy }], under));
const running = (id: string): boolean => row(p, id).classList.contains("running");
assert.equal(running("x0"), true, "it is under way");
assert.deepEqual([running("x1"), raised("x1"), fact("x1")], [false, false, "6s"], "its tile is grey, and it says how long it takes");
assert.equal(row(p, "x1").querySelector(".card-need"), null, "and no more: nothing is short");
start("x1").click();
await wait();
assert.equal(p.server.asked.length, 0, "a tap on a grey one only opens it");
send(p, at([line, line]));
assert.deepEqual([running("x1"), raised("x1"), fact("x1")], [false, true, "6s"]);
start("x1").click();
await wait();
assert.equal(p.server.asked.length, 1);
send(p, at([line, { ...line, blocked: { ...busy, short: [{ store: "s", name: "s", one: null, units: 1 }] } }], under));
assert.deepEqual([running("x1"), raised("x1")], [false, false], "one that is short of something can't be started");
p = await up(at([line, { ...line, group: "could_start", blocked: busy }], { ...under, opened: null }));
assert.deepEqual([running("x1"), raised("x1")], [false, false], "after the opening it is the same tile");

const day = { ...base.days[0]!, active: null };
const above = (): boolean => {
  const all = p.root.querySelector(".work-page")!.children, bar = all.findIndex((n) => n.classList.contains("th-head"));
  assert.equal(all[bar]!.hidden, false, "there is a way to a first mix");
  return bar < all.findIndex((n) => n.classList.contains("work-group"));
};
p = await up(at([{}], { days: [day] }));
const first = (): boolean => !p.root.querySelector(".to-day.first")!.hidden;
assert.deepEqual([above(), first()], [true, true], "no mix was ever made: the way to one is a button over the cards");
send(p, at([{}], { days: [day], mixes: [base.mixes[0]!] }));
assert.deepEqual([above(), first()], [true, false], "with one it is the day");
p = await up(at([{}], { days: [day], opened: null }));
assert.deepEqual([above(), first()], [true, true], "after the opening too, while there is none");
