// The queue on the work page: what is in it and what ends each, taking one out, moving one, and a card's own way in.
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import type { FakeEl } from "../fake-dom";
import { changed, page, payload, wait, type Page } from "./page";

type Shown = Wire["Shown"];
const big = payload<Shown>("largest_mix").view;
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => { const n = p.root.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const as = (change: (v: Wire["View"]) => Wire["View"]) => async (p: Page): Promise<void> => {
  p.held.take(changed({ kind: "view", view: big } as Shown, change));
  await wait();
};
const sent = (p: Page): unknown => p.server.asked.at(-1)?.action;
const TAP = { kind: "tap", card: "c01", until_stages: 2 }, RUN = { kind: "run", card: "c02" };
const MIX = { kind: "mix", mix: "m2", until: { kind: "store", store: "s01", level_units: 144_000_000 } };

// in order, with what ends each, how far a run is, and the hands' own
let p = await page(["largest_mix"]);
assert.deepEqual(all(p, ".queue-name").map((n) => n.textContent), [big.queued[0]!.name, big.queued[1]!.name, "Sundays until red paint 40"]);
assert.deepEqual(all(p, ".queue-row").map((r) => r.querySelector(".queue-on")?.textContent ?? null), [null, "Under way", null]);
assert.equal(one(p, ".queue-done").textContent, "1 / 2 hours of work");
const until = (goal: object) => as((v) => ({ ...v, queued: [{ ...v.queued[2]!, until: goal } as Wire["View"]["queued"][number]], queued_on: null }));
await until({ kind: "share", store: "s01", name: "red paint", share: 5000 })(p);
assert.equal(one(p, ".queue-name").textContent, "Sundays until red paint at 50%");
await until({ kind: "skill", skill: "k1", name: "Painting", level: 5 })(p);
assert.equal(one(p, ".queue-name").textContent, "Sundays until Painting 5");

// a change sends the whole list, as the server takes it
const press = async (row: number, sel: string): Promise<void> => { all(p, ".queue-row")[row]!.querySelector(sel)!.click(); await wait(5); };
p = await page(["largest_mix"]);
await press(0, ".queue-out");
assert.deepEqual(sent(p), { kind: "set_queue", queue: [RUN, MIX] });
p = await page(["largest_mix"]);
await press(2, ".queue-up");
assert.deepEqual(sent(p), { kind: "set_queue", queue: [TAP, MIX, RUN] });
p = await page(["largest_mix"]);
await press(0, ".queue-down");
assert.deepEqual(sent(p), { kind: "set_queue", queue: [RUN, TAP, MIX] });
p = await page(["largest_mix"]);
const asked = p.server.asked.length;
await press(0, ".queue-up");
await press(2, ".queue-down");
assert.equal(p.server.asked.length, asked, "the ends have nowhere to go");
p = await page(["largest_mix"], (s) => { s.act = () => Promise.resolve({ kind: "refused", why: "cant_now", blocked: null, cannot_go: [], view: null } as unknown as Wire["Refused"]); });
await press(0, ".queue-out");
assert.equal(one(p, ".queue .refused").textContent, big.own_words.find((w) => w.word === "cant_now")!.text);

// a card's own way in, by what the queue takes it as
const card = (id: string): FakeEl => all(p, ".work-card").find((c) => c.querySelector(".card-head")!.dataset["card"] === id)!;
const way = (id: string): FakeEl | null => { const b = card(id).querySelector(".card-queue"); return b && !b.hidden ? b : null; };
const empty = as((v) => ({ ...v, queued: [], queued_on: null }));
await (async () => { p = await page(["largest_mix"]); })();
assert.equal(way("c01")!.textContent, "in Next");
assert.equal(way("c00"), null);
await empty(p);
assert.equal(one(p, ".queue").hidden, true);
way("c01")!.click();
await wait(5);
assert.deepEqual(sent(p), { kind: "set_queue", queue: [TAP] }, "one past the stage under way");
p = await page(["largest_mix"]);
await as((v) => ({ ...v, queued: [], queued_on: null, days: [], mixes: [], cards: v.cards.map((c) => (c.card === "c01" ? { ...c, group: "could_start" as const, ready_at: null } : c)) }))(p);
way("c01")!.click();
await wait(5);
assert.deepEqual(sent(p), { kind: "set_queue", queue: [{ ...TAP, until_stages: 1 }] });
p = await page(["largest_mix"]);
await empty(p);
way("c02")!.click();
await wait(5);
assert.deepEqual(sent(p), { kind: "set_queue", queue: [RUN] });
await as((v) => ({ ...v, queued: [], cards: v.cards.map((c) => (c.card === "c01" ? { ...c, one_tap: "start" as const } : c)) }))(p);
assert.equal(way("c01"), null, "what can be started now is started");

// after the opening none of it is there
p = await page(["quiet"]);
assert.equal(all(p, ".card-queue").filter((b) => !b.hidden).length, 0);
assert.equal(one(p, ".queue").hidden, true);
