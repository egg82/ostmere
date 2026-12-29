// The clock of what moves by itself (src/reset/motion/): a slow bar is moved when it has moved a pixel, everything else at one beat, nothing
// in a hidden tab, and all of it is true again at once when the tab is shown.
import assert from "node:assert/strict";
import { BEAT_HZ, join, leave } from "../../../src/reset/motion/beat";
import { moveEndless } from "../../../src/reset/motion/endless";

let now = 1000, timer: { at: number; fn: () => void } | null = null, woke = 0;
const heard = new Map<string, (() => void)[]>();
const tell = (name: string): void => { heard.get(name)?.forEach((fn) => { fn(); }); };
class Effect {
  constructor(readonly target: object, private readonly s: number, private readonly end = Infinity) {}
  getComputedTiming() { return { duration: this.s * 1000, endTime: this.end * 1000 }; }
}
class Moved {
  readonly playState = "paused";
  readonly set: number[] = [];
  constructor(readonly animationName: string, readonly effect: Effect) {}
  set currentTime(at: number) { this.set.push(at); }
}
const track = { parentElement: { clientWidth: 350 } };
const page = { visibilityState: "visible", on: [] as Moved[], getAnimations: () => page.on,
  addEventListener: (name: string, fn: () => void) => { heard.set(name, [...heard.get(name) ?? [], fn]); } };
Object.assign(globalThis, {
  document: page, KeyframeEffect: Effect, getComputedStyle: () => ({ getPropertyValue: () => "0" }),
  window: { devicePixelRatio: 2, setTimeout: (fn: () => void, ms: number) => { timer = { at: now + ms, fn }; return 1; }, clearTimeout: () => { timer = null; } },
});
Object.defineProperty(performance, "now", { value: () => now });
const pass = (seconds: number): void => {
  const end = now + seconds * 1000;
  while (timer !== null && timer.at <= end) { const { at, fn } = timer; timer = null; now = at; woke++; fn(); }
  now = end;
};
const last = (one: Moved | undefined): number => one!.set.at(-1)!;

moveEndless(document);
const slow = new Moved("card-fill", new Effect(track, 7000)), round = new Moved("card-fill", new Effect(track, 20)), done = new Moved("card-fill", new Effect(track, 3, 3));
page.on = [slow];
tell("animationstart");
pass(100);
assert.ok(slow.set.length >= 10 && slow.set.length <= 12 && woke <= 12, `700 pixels in 7000 s: ten moves in 100, not ${slow.set.length}, and as many wakes: ${woke}`);

page.on = [slow, round, done, new Moved("ash-falls", new Effect({}, 48)), new Moved("noted", new Effect({}, 3.2))];
tell("animationstart");
woke = 0;
const lights = (): number => 0;   // a fire's
join(lights);
pass(10);
assert.ok(woke > BEAT_HZ * 9 && woke <= BEAT_HZ * 10 + 1, `all of it at one beat: ${woke} wakes in 10 s`);
assert.ok(round.set.length > BEAT_HZ * 9, "a round of 20 s moves at each");
assert.ok(last(done) >= 3000 && done.set.length <= BEAT_HZ * 3 + 2, "one that has ended is left at its end");

page.visibilityState = "hidden";
tell("visibilitychange");
woke = 0;
pass(60);
assert.equal(woke, 0, "nothing in a hidden tab");
page.visibilityState = "visible";
const before = last(round);
tell("visibilitychange");
assert.ok(last(round) - before >= 60_000, "and where it should be as the tab is shown");

leave(lights);
page.on = [];   // motion off, or the page behind them gone
pass(1);
assert.equal(timer, null, "the clock stops with the last of them");
