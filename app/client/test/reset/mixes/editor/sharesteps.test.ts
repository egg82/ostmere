// The arithmetic of the mix editor's rows (issue 949, ruling 588): plus, minus, a held press, a typed number, the wide page's drag and
// sharing evenly. Shares are whole hundredths of a percent, and none is ever lost or made.
import assert from "node:assert/strict";
import { dragged, evenly, heldWait, idleOf, kept, nudged, STEP, withShare, type Part, type Ref } from "../../../../src/reset/mixes/shares";

const c = (card: string, share: number): Part => ({ kind: "card", card, share, name: null, finished: false });
const ref = (id: string): Ref => ({ kind: "card", id });
const mix = (...shares: number[]): Part[] => shares.map((s, i) => c("abcdefgh"[i]!, s));
const of = (parts: readonly Part[]): number[] => parts.map((p) => p.share);
const press = (parts: readonly Part[], id: string, way: 1 | -1): Part[] => nudged(parts, ref(id), way);
const run = (parts: readonly Part[], id: string, way: 1 | -1, times: number): Part[] => Array.from({ length: times }).reduce<Part[]>((at) => press(at, id, way), [...parts]);

// one plus is the whole change between two jobs, and four make 70 and 30 of an even pair
assert.equal(STEP, 500);
assert.deepEqual(of(press(mix(5000, 5000), "a", 1)), [5500, 4500]);
assert.deepEqual(of(run(mix(5000, 5000), "a", 1, 4)), [7000, 3000]);
// idle time first, then the largest for the rest
assert.deepEqual(of(press(mix(3000, 2000), "b", 1)), [3000, 2500]);
assert.deepEqual(of(press(mix(5000, 2000, 2800), "b", 1)), [4700, 2500, 2800]);
assert.deepEqual(of(press(mix(5000, 2000, 3000), "b", 1)), [4500, 2500, 3000]);
// the job pressed is never its own giver, though it is the largest
assert.deepEqual(of(press(mix(6000, 1000, 3000), "a", 1)), [6500, 1000, 2500]);
// minus gives to idle time and to no job
assert.deepEqual([of(press(mix(5000, 5000), "a", -1)), idleOf(press(mix(5000, 5000), "a", -1))], [[4500, 5000], 500]);

// two with the same largest share give alike; one that is larger gives until it is level with the next, and then both do
assert.deepEqual(of(press(mix(4000, 4000, 2000), "c", 1)), [3750, 3750, 2500]);
assert.deepEqual(of(press(mix(4000, 3800, 2200), "c", 1)), [3750, 3750, 2500]);
assert.deepEqual(of(press(mix(3334, 3333, 3333), "c", 1)).reduce((a, b) => a + b), 10_000);
// so through a run no giver ever gets any back, and those level stay level but for the odd hundredth
let at = mix(4000, 3700, 1500, 800);
for (let n = 0; n < 20; n += 1) {
  const next = press(at, "d", 1), [a, b, third] = of(next) as [number, number, number];
  for (const i of [0, 1, 2]) assert.ok(next[i]!.share <= at[i]!.share, `press ${n}: ${of(at).join()} then ${of(next).join()}`);
  assert.ok(Math.max(a, b, third) - a <= 1 || a - Math.max(b, third) > 0);
  assert.ok(n === 0 || Math.abs(a - b) <= 1, `level after press ${n}: ${a}, ${b}`);
  assert.equal(idleOf(next), 0);
  at = next;
}

// the ends of the range: 0 and the whole, reached exactly from any share, and nothing changes past them
assert.deepEqual(of(run(mix(4160, 5840), "a", 1, 12)), [10_000, 0]);
assert.deepEqual(press(mix(10_000, 0), "a", 1), mix(10_000, 0));
assert.deepEqual(of(run(mix(1160, 5000), "a", -1, 3)), [0, 5000]);
assert.deepEqual(press(mix(0, 5000), "a", -1), mix(0, 5000));

// a typed number is taken and given back by the same rule
assert.deepEqual(of(withShare(mix(5000, 5000), ref("a"), 7000)), [7000, 3000]);
assert.deepEqual(of(withShare(mix(5000, 5000), ref("a"), 725)), [725, 5000]);
assert.deepEqual(of(withShare(mix(5000, 3000), ref("a"), 10_000)), [10_000, 0]);
assert.deepEqual(of(withShare(mix(5000, 3000), ref("z"), 3000)), [4000, 3000, 3000]);

// evenly: the whole of it, alike to the hundredth; a card that is gone gets none
assert.deepEqual(of(evenly(mix(9000, 0, 100), [])), [3334, 3333, 3333]);
assert.deepEqual(of(evenly(mix(1, 2, 3, 0), [ref("d")])), [3334, 3333, 3333, 0]);
assert.deepEqual(evenly([], []), []);
assert.deepEqual(of(evenly(mix(9000, 100), [ref("a"), ref("b")])), [9000, 100]);   // nobody left to share it

// a border dragged moves share between the two at it, and the last one's between it and idle time
assert.deepEqual(of(dragged(mix(5000, 3000, 1000), 0, 6000)), [6000, 2000, 1000]);
assert.deepEqual(of(dragged(mix(5000, 3000, 1000), 0, 9900)), [8000, 0, 1000]);
assert.deepEqual(of(dragged(mix(5000, 3000, 1000), 1, 5040)), [5000, 40, 3960]);
assert.deepEqual(of(dragged(mix(5000, 3000, 1000), 2, 12_000)), [5000, 3000, 2000]);
assert.deepEqual(of(dragged(mix(5000, 3000, 1000), 1, 3000)), [5000, 0, 4000]);

// whatever is pressed, in whatever order, every share is a whole number from 0 up and they never pass the whole
let seed = 7;
const roll = (n: number): number => { seed = (seed * 48_271) % 2_147_483_647; return seed % n; };
for (let game = 0; game < 60; game += 1) {
  let parts = mix(...Array.from({ length: 1 + roll(8) }, () => roll(1250)));
  for (let n = 0; n < 40; n += 1) {
    const i = roll(parts.length), was = parts, r = ref("abcdefgh"[i]!), way = roll(2) ? 1 : -1;
    const kind = roll(5);
    parts = kind < 3 ? nudged(parts, r, way) : kind === 3 ? withShare(parts, r, roll(10_001)) : dragged(parts, i, roll(10_001));
    assert.ok(parts.every((p) => Number.isInteger(p.share) && p.share >= 0) && idleOf(parts) >= 0, `${of(was).join()} then ${of(parts).join()}`);
    const step = way > 0 ? Math.min(10_000, (Math.floor(was[i]!.share / STEP) + 1) * STEP) - was[i]!.share : was[i]!.share - Math.max(0, (Math.ceil(was[i]!.share / STEP) - 1) * STEP);
    if (kind < 3 && way > 0) assert.equal(idleOf(parts), Math.max(0, idleOf(was) - step));
    if (kind < 3 && way < 0) assert.equal(idleOf(parts), idleOf(was) + step);
  }
}

// held: a wait before it repeats, then steadily, then faster, and the whole range within three seconds
const waits = Array.from({ length: 20 }, (_, n) => heldWait(n));
assert.ok(waits[0]! > waits[1]! && waits[1]! > waits.at(-1)!);
assert.ok(waits.every((w, n) => n === 0 || w <= waits[n - 1]!));
assert.ok(waits.reduce((a, b) => a + b) < 3000);

// what is sent has a part's kind, id and share alone: the server takes nothing else
assert.deepEqual(kept([Object.assign(c("a", 100), { name: "A", finished: true })]), [c("a", 100)]);
