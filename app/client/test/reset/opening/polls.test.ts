// How often the page asks while it is open, counted on a clock of its own: seldom once nobody has touched it for five minutes, at once
// when it is touched again, and never while it is hidden.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { keepUp } from "../../../src/reset/keep";
import type { Actions } from "../../../src/reset/shell/actions";
import { Held } from "../../../src/reset/shell/held";
import { payload } from "../page";

type View = Wire["View"];
const view = payload<Wire["Shown"]>("thirty_cards").view;
const still: View = { ...view, queued: [], queued_on: null, cards: view.cards.map((c) => ({ ...c, ready_at: null, back_at: null })) };
const due: View = { ...still, cards: still.cards.map((c, i) => (i === 0 ? { ...c, ready_at: still.at + 3 } : c)) };
const HOUR = 3_600_000;
const was = { now: Date.now, window: globalThis.window, document: globalThis.document };

/** A page that was opened just now on `shown`, which every ask is answered with again. */
function opened(shown: View) {
  let now = 0, last = 0, failing = false;
  const timers = new Map<number, { at: number; f: () => void }>();
  const heard = new Map<string, (() => void)[]>();
  const hear = (type: string, f: () => void): void => { heard.set(type, [...(heard.get(type) ?? []), f]); };
  const asks: number[] = [];
  const document = { visibilityState: "visible", addEventListener: hear };
  Date.now = () => now;
  Object.assign(globalThis, { document, window: {
    addEventListener: hear,
    setTimeout: (f: () => void, ms: number) => { timers.set(++last, { at: now + ms, f }); return last; },
    clearTimeout: (id: number) => { timers.delete(id); },
  } });
  const held = new Held();
  const open = (): Promise<null> => {
    asks.push(now);
    if (failing) return Promise.reject(new TypeError("no answer"));
    held.take({ kind: "view", view: shown });
    return Promise.resolve(null);
  };
  keepUp(held, { open } as Partial<Actions> as Actions);
  held.take({ kind: "view", view: shown });
  return {
    asks,
    async pass(ms: number): Promise<void> {
      const end = now + ms;
      for (;;) {
        const next = [...timers].sort((a, b) => a[1].at - b[1].at)[0];
        if (!next || next[1].at > end) break;
        timers.delete(next[0]);
        now = next[1].at;
        next[1].f();
        await Promise.resolve();
        await Promise.resolve();
      }
      now = end;
    },
    fire(type: string): void { for (const f of heard.get(type) ?? []) f(); },
    look(state: "hidden" | "visible"): void { document.visibilityState = state; this.fire("visibilitychange"); },
    fail(on: boolean): void { failing = on; },
  };
}

const gaps = (asks: number[]): number[] => asks.slice(1).map((at, i) => at - asks[i]!);

// an hour untouched, nothing due: every 10 s for five minutes, then once a minute
{
  const p = opened(still);
  await p.pass(HOUR);
  assert.equal(p.asks.length, 30 + 55, "asks in an untouched hour with nothing due");
}

// something due every 3 s: at its moment for five minutes, then at most once in 10 s
{
  const p = opened(due);
  await p.pass(HOUR);
  assert.equal(p.asks.length, 100 + 330, "asks in an untouched hour with something due every 3 s");
  assert.equal(Math.min(...gaps(p.asks).slice(100)), 10_000);
}

// each kind of touch wakes it, once, at once
for (const touch of ["pointerdown", "pointermove", "keydown", "wheel", "touchstart"]) {
  const p = opened(still);
  await p.pass(HOUR);
  const before = p.asks.length;
  p.fire(touch);
  p.fire(touch);
  assert.equal(p.asks.length, before + 1, `${touch}: asked at once, and once`);
  await p.pass(10_000);
  assert.equal(p.asks.length, before + 2, `${touch}: and 10 s later`);
}

// a touch before the five minutes are out asks nothing of its own, and counts them anew
{
  const p = opened(still);
  await p.pass(4 * 60_000);
  const before = p.asks.length;
  p.fire("keydown");
  assert.equal(p.asks.length, before);
  await p.pass(4 * 60_000);
  assert.equal(p.asks.length, before + 24);
}

// hidden: nothing, at once when shown again, and a failed ask is tried again
{
  const p = opened(due);
  p.look("hidden");
  await p.pass(HOUR);
  p.fire("pointermove");
  assert.equal(p.asks.length, 0, "a hidden page asked");
  p.fail(true);
  p.look("visible");
  assert.equal(p.asks.length, 1, "not asked when shown again");
  await Promise.resolve();   // the failure comes back
  await p.pass(10_000);
  assert.equal(p.asks.length, 2, "a failed ask wasn't tried again");
}

Date.now = was.now;
Object.assign(globalThis, { window: was.window, document: was.document });
