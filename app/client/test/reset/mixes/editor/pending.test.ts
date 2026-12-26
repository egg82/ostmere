// SC39 while the answer is out: each number says what it was and that what it will be isn't here yet, and only the answer to the
// last edit fills it in. A job's store, its goal, and a falling store that no row makes.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { changed, page, payload, wait } from "../../page";
import { nudge, one, press, rows } from "./helpers";

const shown = payload<Wire["Shown"]>("mixes/small");
const { view } = shown;
const given = payload<Wire["Preview"]>("mixes/small_after");
const goal = view.cards.find((c) => c.card === "c01")!;
/** An answer in which s00 and s02 go at these rates and the goal lands in this many hours. */
const answer = (s00: number, s02: number, hours: number): Wire["Preview"] => ({
  ...given,
  landings: [{ card: goal.card, name: goal.name, lands_at: view.at + hours * 3600, short_of: null }],
  stores_after: given.stores_after.map((s) => (s.store === "s00" ? { ...s, rate: s00 } : s.store === "s02" ? { ...s, rate: s02 } : s)),
});
const asSaved = answer(1250, -50, 9);
const asked: ((got: Wire["Preview"]) => void)[] = [];
const p = await page(["mixes/small", "mixes/small_after"], (server) => {
  // the job with a closed row fills a full store
  server.open = () => Promise.resolve(changed(shown, (v) => ({ ...v, days: v.days.map((d) => ({ ...d, full: [{ store: "s04", name: "marbles", one: "marble", card: "c04", wasted: 900 }] })) })));
  server.preview = (request) => (request.trying.some((a) => a.kind === "save_mix") ? new Promise((done) => { asked.push(done); }) : Promise.resolve(asSaved));
});
press(one(p, ".th-edit"));
await wait();

const store = (): string => rows(p)[0]!.querySelector(".mt-does > li")!.textContent;
const falling = (): string => one(p, ".mix-rows").children.at(-1)!.querySelector(".mt-r > small")!.textContent;
const goalSays = (): string => (one(p, ".mt-goal").hidden ? "" : one(p, ".mt-goal").children.at(-1)!.textContent);
const reads = (): string[] => [store(), falling(), goalSays()];
const answered = async (got: Wire["Preview"], which = asked.length - 1): Promise<void> => { asked[which]!(got); await wait(); };

// a late answer: nothing that stood before the edit is read as what will be
nudge(p, 0, "less");
await wait();
const out = reads();
const closed = (): string => rows(p)[2]!.querySelector(".mt-tap > small")!.textContent;
assert.ok(closed().endsWith("after \u2026"), `a full store on a closed row: ${closed()}`);
assert.ok(out[0]!.endsWith("after \u2026 an hour"), out[0]);
assert.ok(out[1]!.endsWith("after \u2026 an hour"), out[1]);
await answered(answer(1100, -80, 7));
const first = reads();
assert.ok(!first.join().includes("\u2026"), first.join(" | "));
assert.ok(first[2]!.includes("7 hours"), first[2]);

// an answer to an older edit is not shown as the newest one's
await wait(170);
nudge(p, 0, "less");
await wait(170);
nudge(p, 0, "less");
await wait(170);
assert.equal(asked.length, 2, "the newest waits for the one that is out");
await answered(answer(900, -60, 6), 1);
assert.equal(asked.length, 3);
const older = reads();
assert.ok(older[0]!.endsWith("after \u2026 an hour"), older[0]);
assert.ok(older[1]!.endsWith("after \u2026 an hour"), older[1]);
assert.ok(older[2]!.includes("\u2026") && !older[2]!.includes("6 hours"), `the goal keeps its line: ${older[2]}`);
await answered(answer(700, -40, 4));
const last = reads();
assert.ok(!last.join().includes("\u2026") && last[2]!.includes("4 hours"), last.join(" | "));
assert.ok(last[0] !== first[0] && last[1] !== first[1], last.join(" | "));

// no answer at all is asked for again, and nothing is made up meanwhile
let lost = 0;
p.server.preview = (request) => (request.trying.some((a) => a.kind === "save_mix") && lost++ === 0 ? Promise.reject(new Error("lost")) : Promise.resolve(answer(500, -30, 3)));
await wait(170);
nudge(p, 0, "less");
await wait();
assert.ok(store().endsWith("after \u2026 an hour"), store());
await wait(2300);
assert.ok(!store().includes("\u2026"), store());
