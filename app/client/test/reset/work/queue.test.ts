// The queue on the work page: what is in it and what ends each, taking one out, moving one, and a card's own way in.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { pointer, type FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";
import { drag, handleOf, step } from "../press/handle";

type Shown = Wire["Shown"];
const big = payload<Shown>("largest_mix").view;
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => { const n = p.root.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const as = (change: (v: Wire["View"]) => Wire["View"]) => async (p: Page): Promise<void> => {
  p.held.take(changed({ kind: "view", view: big } as Shown, change));
  await wait();
};
const sent = (p: Page): unknown => p.server.asked.at(-1)?.action;
const TAP = { kind: "tap", card: "c01", times: 2, before_rules: false }, RUN = { kind: "run", times: 3, before_rules: false, card: "c02" };
const MIX = { kind: "mix", mix: "m2", until: { kind: "store", store: "s01", level_units: 144_000_000 } };

// in order, with what ends each, how far a run is, and the hands' own
let p = await page(["largest_mix"]);
const next = (q: Page): FakeEl[] => q.root.querySelector(".tq-queue-list")!.querySelectorAll(".tq-row");
const names = (q: Page): string[] => next(q).map((r) => r.querySelector(".tq-name")!.textContent);
assert.deepEqual(names(p), [`${big.queued[0]!.name} ×2`, `${big.queued[1]!.name} ×2`, "Sundays"]);
assert.deepEqual(next(p).map((r) => r.querySelector(".tq-on")?.textContent ?? null), [null, "Under way", null]);
assert.equal(one(p, ".tq-done").textContent, "1 / 2 hours of work");
assert.equal(one(p, ".tq-until").textContent, "until red paint 40");
const until = (goal: object) => as((v) => ({ ...v, queued: [{ ...v.queued[2]!, until: goal } as Wire["View"]["queued"][number]], queued_on: null }));
await until({ kind: "share", store: "s01", name: "red paint", share: 5000 })(p);
assert.equal(one(p, ".tq-until").textContent, "until red paint 50% full");
await until({ kind: "skill", skill: "k1", name: "Painting", level: 5 })(p);
assert.equal(one(p, ".tq-until").textContent, "until Painting 5");

// a change sends the whole list, as the server takes it
const press = async (row: number, sel: string): Promise<void> => { next(p)[row]!.querySelector(sel)!.click(); await wait(5); };
p = await page(["largest_mix"]);
await press(0, ".tq-side");
assert.deepEqual(sent(p), { kind: "set_queue", queue: [{ ...TAP, times: 1 }, RUN, MIX], tapped: false }, "one off");
assert.equal(handleOf(next(p)[1]!)?.hidden ?? true, true, "the one under way stays where it is");
p = await page(["largest_mix"]);
step(next(p)[2]!, -1);
await wait(5);
assert.deepEqual(sent(p), { kind: "set_queue", queue: [MIX, RUN, TAP], tapped: false });
p = await page(["largest_mix"]);
drag(next(p), 0, 2);
await wait(5);
assert.deepEqual(sent(p), { kind: "set_queue", queue: [MIX, RUN, TAP], tapped: false }, "moved there, past the one under way");
p = await page(["largest_mix"]);
const asked = p.server.asked.length;
drag(next(p), 0, 0);
await wait(5);
assert.equal(p.server.asked.length, asked, "its own place moves nothing");
handleOf(next(p)[0]!)!.dispatchEvent(pointer("pointerdown", 10, 10));   // a touch sends no click after its drag: the next tap is heard
handleOf(next(p)[0]!)!.dispatchEvent(pointer("pointerup", 10, 10));
await press(0, ".rule-handle");
assert.equal(next(p)[0]!.querySelector(".row-menu")!.hidden, false);
await press(0, ".rule-handle");
assert.ok(next(p)[0]!.querySelector(".row-menu")!.hidden, "and a second tap shuts its menu");
const { cannot_go } = payload<Wire["Refused"]>("refused/left_out");
p = await page(["largest_mix", "refused/left_out"]);
await press(0, ".tq-side");
assert.equal(one(p, ".tq-queue-list > .refused").textContent, cannot_go.map((k) => `${k.name}: ${k.because}`).join(" "));

// a card's own way in, by what the queue takes it as
const card = (id: string): FakeEl => all(p, ".work-card").find((c) => c.querySelector(".card-more")!.dataset["card"] === id)!;
const way = (id: string): FakeEl | null => { const b = card(id).querySelector(".card-queue"); return b && !b.hidden ? b : null; };
const empty = as((v) => ({ ...v, queued: [], queued_on: null }));
await (async () => { p = await page(["largest_mix"]); })();
await as((v) => ({ ...v, queued: [{ ...v.queued[0]!, ...TAP } as Wire["View"]["queued"][number]], queued_on: null, cards: v.cards.map((c) => (c.card === "c01" ? { ...c, in_next: 2 } : c)) }))(p);
assert.equal(way("c01")!.getAttribute("title"), "Next ×2");
assert.equal(way("c00"), null);
await empty(p);
assert.equal(way("c01"), null, "it waits for something else too");
assert.equal(way("c02")!.getAttribute("title"), "Add to Next", "a line of the mix that can start");
assert.equal(way("c04")!.getAttribute("title"), "Add to Next", "though nobody can say when (672)");
assert.equal(way("c03")!.getAttribute("title"), "Add to Next");
await as((v) => ({ ...v, queued: [], queued_on: null, cards: v.cards.map((c) => (c.card === "c01" ? { ...c, group: "under_way" as const, may_queue: true, opens_at: v.at + 60 } : c)) }))(p);
way("c01")!.click();
await wait(5);
assert.deepEqual(sent(p), { kind: "set_queue", queue: [{ ...TAP, times: 1 }], tapped: false }, "the stage that others have under way");
p = await page(["largest_mix"]);
await as((v) => ({ ...v, queued: [], queued_on: null, days: [], mixes: [], cards: v.cards.map((c) => (c.card === "c01" ? { ...c, group: "could_start" as const, ready_at: null, may_queue: true, opens_at: v.at + 60 } : c)) }))(p);
way("c01")!.click();
await wait(5);
assert.deepEqual(sent(p), { kind: "set_queue", queue: [{ ...TAP, times: 1 }], tapped: false });
await as((v) => ({ ...v, queued: [], cards: v.cards.map((c) => (c.card === "c01" ? { ...c, one_tap: "start" as const, opens_at: null } : c)) }))(p);
assert.equal(way("c01")!.getAttribute("title"), "Add to Next", "what can be started has it too");

// after the opening none of it is there
p = await page(["quiet"]);
assert.equal(all(p, ".card-queue").filter((b) => !b.hidden).length, 0);
assert.equal(one(p, ".tq-queue-list").hidden, true);
