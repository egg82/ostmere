// The beds (SC62): at most four, the latest stretch's first, none in or out at once, and on under a scene. The speaker is
// run on an audio clock that only this file moves, over params whose value stays what it was set to.
import assert from "node:assert/strict";
import { BEDS_MOST, BED_FADE_MS, UNDER_DB, UNDER_MS } from "../../../src/reset/sound/beds";
import { pick } from "../../../src/reset/sound/pick";
import { webSpeaker, type SpeakerContext } from "../../../src/reset/sound/speaker";
import { wait } from "../page";
import { device, hush, MIN, sound } from "./device";

assert.deepEqual([BEDS_MOST, BED_FADE_MS, UNDER_DB, UNDER_MS], [4, 4000, 6, 6000]);

const [a, b, c, d, e] = ["a", "b", "c", "d", "e"].map((id) => sound(id, "bed", [id]));
const ids = (list: ReturnType<typeof pick>) => list.looping.map((s) => s.sound);
assert.deepEqual(ids(pick([a!, b!, c!, d!, e!], "town")), ["a", "b", "c", "d"]);
// a silence's own recording is one of the four
assert.deepEqual(ids(pick([{ ...hush, keeps: ["a", "b", "c", "d"] }, a!, b!, c!, d!], "town")), ["dust", "a", "b", "c"]);
assert.deepEqual(ids(pick([{ ...hush, recordings: [], keeps: ["a", "b", "c", "d"] }, a!, b!, c!, d!], "town")), ["dust", "a", "b", "c", "d"]);

// no level picked: an earlier file of the run may have left one
Object.assign(globalThis, { localStorage: { getItem: () => null, setItem: () => undefined, removeItem: () => undefined } });

// on the real speaker: what each bed is heard at, as the product of the gains it goes through
type Event = { kind: "set" | "ramp"; v: number; t: number };
let now = 0;
function param(start: number) {
  let events: Event[] = [];
  const at = (t: number): number => {
    let v = start, from = 0;
    for (const e of events) {
      if (e.t <= t) v = e.v;
      else { if (e.kind === "ramp") v += (e.v - v) * (t - from) / (e.t - from); break; }
      from = e.t;
    }
    return v;
  };
  return {
    at,
    set value(v: number) { start = v; events = []; },
    get value() { return start; },
    cancelScheduledValues: (t: number) => { events = events.filter((e) => e.t < t); },
    setValueAtTime: (v: number, t: number) => { events.push({ kind: "set", v, t }); },
    linearRampToValueAtTime: (v: number, t: number) => { events.push({ kind: "ramp", v, t }); },
  };
}

interface Node { gain: ReturnType<typeof param>; to: Node | null; connect(to: unknown): void }
const sources: { name: string; to: Node | null }[] = [];
const context: SpeakerContext = {
  state: "running", get currentTime() { return now; }, destination: null,
  createGain: () => { const node: Node = { gain: param(1), to: null, connect: (to) => { node.to = to as Node | null; } }; return node; },
  createBufferSource: () => {
    const made = { name: "", to: null as Node | null };
    sources.push(made);
    return { set buffer(v: unknown) { made.name = String(v); }, get buffer() { return made.name; }, loop: false, playbackRate: { value: 1 }, onended: null,
      connect: (to: unknown) => { made.to = to as Node; }, start: () => undefined };
  },
  decodeAudioData: async (bytes) => new TextDecoder().decode(bytes),
  resume: async () => undefined, suspend: async () => undefined,
};
const speaker = webSpeaker({
  makeContext: () => context, fetchBytes: async (r) => new TextEncoder().encode(r).buffer as ArrayBuffer,
  page: { hidden: false, addEventListener: () => undefined }, mute: { get: () => true, set: () => undefined },
});
speaker.unlock();
for (const recording of ["wind", "rain"]) assert.equal(await speaker.load("bed", recording), true);
await wait();
/** The level a bed is heard at, against its full level. */
function heard(name: string, t = now): number {
  let level = 1;
  for (let node = sources.find((s) => s.name === name)!.to; node; node = node.to) level *= node.gain.at(t);
  return level / 10 ** (-12 / 20);
}
const near = (got: number, want: number, what: string) => assert.ok(Math.abs(got - want) < 0.001, `${what}: ${got}, not ${want}`);
const from = (t: number, name = "wind") => heard(name, t);

now = 10;
speaker.bed("wind", true);
near(from(10), 0, "it begins at nothing");
near(from(12), 0.5, "halfway up");
near(from(14), 1, "up in 4 s");
// turned round halfway, each way, it goes on from the level it has
now = 12;
speaker.bed("wind", false);
near(from(12), 0.5, "turned down halfway");
near(from(14), 0.25, "going");
near(from(16), 0, "gone in 4 s");
now = 14;
speaker.bed("wind", true);
near(from(14), 0.25, "turned up again");
near(from(18), 1, "back");

// one takes another's place: they cross
now = 20;
speaker.bed("wind", false);
speaker.bed("rain", true);
for (let t = 20; t <= 24; t += 0.5) near(heard("wind", t) + heard("rain", t), 1, `crossing at ${t}`);

// under a scene, 6 dB down over 6 s and back over 6 s
const under = 10 ** (-6 / 20);
now = 30;
speaker.under(true);
near(from(30, "rain"), 1, "as the scene opens");
near(from(33, "rain"), (1 + under) / 2, "easing");
near(from(36, "rain"), under, "6 dB down");
now = 33;
speaker.under(false);
near(from(33, "rain"), (1 + under) / 2, "the scene shut halfway");
near(from(39, "rain"), 1, "back");
now = 40;
speaker.under(true);
speaker.under(true);
now = 50;
// a bed that comes under a scene comes at the scene's level
speaker.bed("wind", true);
near(from(54), under, "risen under the scene");
speaker.under(false);

// a scene opened before the first sound: the beds rise to the eased level
{
  sources.length = 0;
  now = 100;
  const early = webSpeaker({
    makeContext: () => context, fetchBytes: async (r) => new TextEncoder().encode(r).buffer as ArrayBuffer,
    page: { hidden: false, addEventListener: () => undefined }, mute: { get: () => true, set: () => undefined },
  });
  early.under(true);
  early.unlock();
  await early.load("bed", "wind");
  await wait();
  early.bed("wind", true);
  near(from(104), under, "eased from the start");
}

// what is played: the beds go on under a scene, and the speaker is told of it
{
  const made = device();
  const page = await made.visit([a!, b!]);
  made.beds.length = 0;
  page.state.scene = true;
  await page.pass(2000);
  page.state.scene = false;
  await page.tap();
  assert.deepEqual([made.beds, made.unders], [[], [true, false]]);
}

// the one going waits for the one coming to be ready, so that they cross
{
  const made = device(), page = await made.visit([a!]);
  made.beds.length = 0;
  let ready: () => void = () => undefined;
  made.slow.set("b", new Promise((done) => { ready = done; }));
  await page.draw([b!]);
  assert.deepEqual(made.beds, [], "nothing leaves while its place is still empty");
  ready();
  await page.pass(1000);
  assert.deepEqual(made.beds, ["a off", "b on"]);
}

// one long absence and many short visits come to the same beds
{
  const going = (lines: readonly string[]) => {
    const on = new Set<string>();
    for (const line of lines) { const [name, how] = line.split(" "); if (how === "on") on.add(name!); else on.delete(name!); }
    return [...on].sort();
  };
  const views = [[a!], [b!, a!], [c!, b!, a!], [d!, c!, b!, a!], [d!, b!, a!]];
  const often = device(), short = await often.visit(views[0]);
  for (const view of views) { await short.draw(view); await short.pass(MIN); }
  const once = device();
  await (await once.visit(views[0])).hide(true);
  often.clock.at += MIN;
  await (await once.visit(views.at(-1))).pass(MIN);
  assert.deepEqual(going(often.beds), ["a", "b", "d"]);
  assert.deepEqual(going(once.beds.slice(1)), ["a", "b", "d"]);
}
