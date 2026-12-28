// A tap made while an earlier one has no answer is not thrown away: in the queue's order, its take-out, "Next mix" and the list of
// mixes. Each is worked out from the page as it stands when its turn comes. The server here answers only when the test says.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { entryOf, type Entry, type Row } from "../../../src/reset/queue/entries";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

type View = Wire["View"];
const big = payload<Wire["Shown"]>("largest_mix").view;
const [TAP, RUN, MIX] = big.queued.map(entryOf) as [Entry, Entry, Entry];
/** The opening, with two mixes to pick between: "Next mix" is there. */
import { key } from "./handle";
const opening = (v: View): View => ({ ...v, queued_on: null, opened: payload<Wire["Shown"]>("first_day").view.opened, mixes: v.mixes.map((m) => ({ ...m, retired: null })) });
const goal: Wire["Preview"]["goals"][number] = { until: { kind: "skill", skill: "k1", name: "Painting", level: 5 }, lands_at: big.at + 3600 };

const rowFor = (view: View, e: Entry): Row => {
  if (e.kind === "mix") return view.queued.find((r) => r.kind === "mix" && r.mix === e.mix) ?? { kind: "mix", mix: e.mix, name: "Added", until: goal.until, cant_start: false, job: null, lacks: [], held: null };
  return { ...view.queued.find((r) => r.kind === e.kind && r.card === e.card)!, times: e.times } as Row;
};

/** Nobody's hands are on a row, so every one of them can be moved and taken from. */
const still = (v: View): View => ({ ...v, queued_on: null });
const one = { ...TAP, times: 1 } as Entry, two = { ...RUN, times: 2 } as Entry;

async function slow(change: (v: View) => View = still) {
  let now = change(big);
  const p = await page(["largest_mix"], (s) => {
    s.open = () => Promise.resolve({ kind: "view", view: now });
    s.preview = () => Promise.resolve({ ...payload<Wire["Preview"]>("preview"), goals: [goal] });
  });
  const asked: { after: number; action: Parameters<Page["server"]["act"]>[0]["action"] }[] = [];
  const pending: ((refuse: boolean) => void)[] = [];
  p.server.act = (body) => new Promise((done) => {
    asked.push(body);
    pending.push((refuse) => {
      const { action } = body;
      if (refuse || body.after !== now.actions) {
        done({ kind: "refused", why: refuse ? "busy" : "stale", blocked: null, cannot_go: [], view: now });
        return;
      }
      now = { ...now, actions: now.actions + 1 };
      if (action.kind === "set_queue") now = { ...now, queued: action.queue.map((e) => rowFor(now, e)), queued_on: null };
      if (action.kind === "run_mix") now = { ...now, days: now.days.map((d) => (d.owner === action.owner ? { ...d, active: action.mix, running: action.mix } : d)) };
      done({ kind: "view", view: now });
    });
  });
  const answer = async (refuse = false): Promise<void> => { await wait(5); pending.shift()?.(refuse); await wait(5); };
  return {
    p, answer,
    all: async (): Promise<void> => { for (let i = 0; i < 6; i++) await answer(); },
    queues: () => asked.map((a) => (a.action.kind === "set_queue" ? a.action.queue : a.action)),
    asked, left: (): Entry[] => now.queued.flatMap((r) => entryOf(r) ?? []), view: (): View => now,
  };
}

const rows = (p: Page): FakeEl[] => p.root.querySelector(".tq-queue-list")!.querySelectorAll(".tq-row");
const press = async (node: FakeEl): Promise<void> => { node.dispatchEvent(new FakeEvent("click", { detail: 1 })); await wait(5); };
const out = (p: Page, at: number): Promise<void> => press(rows(p)[at]!.querySelector(".tq-side")!);
const arrow = async (p: Page, at: number, k: string): Promise<void> => { key(rows(p)[at]!, k); await wait(5); };
const plan = async (p: Page): Promise<void> => {
  await wait(200);   // what it foretells is asked at most this often (mixes/forecast.ts, EVERY_MS)
  for (const sel of [".plan-open", ".plan-mix", ".plan-goal"]) await press(p.root.querySelector(`.tq-queue-list ${sel}`)!);
};
const added = (mix: string): Entry => ({ kind: "mix", mix, until: { kind: "skill", skill: "k1", level: 5 } });

// one taken off two rows: the second waits, and is taken from what the first left
let s = await slow();
await out(s.p, 0);
await out(s.p, 1);
assert.equal(s.asked.length, 1, "one at a time");
await s.all();
assert.deepEqual([s.queues(), s.left()], [[[one, RUN, MIX], [one, two, MIX]], [one, two, MIX]]);

// a row's button tapped more often than the row has: one off a tap, the row with the last, and no more
s = await slow();
await out(s.p, 0);
await out(s.p, 0);
await out(s.p, 0);
await s.all();
assert.deepEqual([s.asked.length, s.left()], [2, [RUN, MIX]]);

// the same job in two rows: one is taken off each
const twice = (v: View): View => ({ ...v, queued: [v.queued[1]!, v.queued[1]!, v.queued[0]!], queued_on: null });
s = await slow(twice);
await out(s.p, 0);
await out(s.p, 1);
await s.all();
assert.deepEqual(s.left(), [two, two, TAP]);

// one entry moved twice before the answer: both count, the second from where the first put it
s = await slow();
await arrow(s.p, 0, "ArrowDown");
await arrow(s.p, 0, "ArrowDown");
await s.all();
assert.deepEqual([s.queues(), s.left()], [[[RUN, TAP, MIX], [RUN, MIX, TAP]], [RUN, MIX, TAP]]);

// moved and put back before the answer, while its row still stands first
s = await slow();
await arrow(s.p, 0, "ArrowDown");
await arrow(s.p, 0, "ArrowUp");
await s.all();
assert.deepEqual([s.asked.length, s.left()], [2, [TAP, RUN, MIX]]);

// refused: what was waiting is dropped, and the next tap is made and sent
s = await slow();
await out(s.p, 0);
await out(s.p, 1);
await s.answer(true);
await s.all();
assert.deepEqual([s.asked.length, s.left()], [1, [TAP, RUN, MIX]]);
await out(s.p, 1);
await s.all();
assert.deepEqual(s.left(), [TAP, two, MIX]);

// the page isn't told an answer while a finger is down: what follows is still made on that answer
s = await slow();
s.p.held.tellWhen = () => undefined;
await out(s.p, 0);
await s.answer();
await out(s.p, 1);
await s.all();
assert.deepEqual([s.queues()[1], s.left()], [[one, two, MIX], [one, two, MIX]]);

// "Next mix" picked while a take-out is out, and a take-out while that pick is out
s = await slow(opening);
await out(s.p, 0);
await plan(s.p);
await s.all();
assert.deepEqual(s.left(), [one, RUN, MIX, added("m1")]);
s = await slow(opening);
await plan(s.p);
await out(s.p, 0);
await s.all();
assert.deepEqual(s.left(), [one, RUN, MIX, added("m1")]);

// two picks, the second before the first is answered: both are at the end
s = await slow(opening);
await plan(s.p);
await plan(s.p);
await s.all();
assert.deepEqual(s.left(), [TAP, RUN, MIX, added("m1"), added("m1")]);

// the list of mixes: another, and back to the first before the answer
const listed = (p: Page): FakeEl[] => p.root.querySelectorAll(".th-head .tq-row");
const use = async (p: Page, name: string): Promise<void> => {
  await press(p.root.querySelector(".th-head .th-mix")!);
  await press(listed(p).find((r) => r.querySelector(".tq-name")!.textContent === name)!.querySelector(".tq-pick")!);
};
const day = big.days[0]!;
const [was, other] = [big.mixes.find((m) => m.mix === day.active)!, big.mixes.find((m) => m.mix !== day.active)!];
s = await slow((v) => ({ ...opening(v), days: v.days.map((d) => ({ ...d, running: d.active, rule_on: null, job: null })) }));
await use(s.p, other.name);
await use(s.p, was.name);
await s.all();
assert.deepEqual([s.asked.map((a) => (a.action.kind === "run_mix" ? a.action.mix : a.action.kind)), s.view().days[0]!.active], [[other.mix, was.mix], was.mix]);
