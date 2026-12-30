// The three levels (SC65): Music's, Ambience's and the Buttons', between the recordings' players and the one way out.
import assert from "node:assert/strict";
import { choose, chosen } from "../../../src/prefs/choices";
import { gainOf } from "../../../src/reset/sound/levels";
import { webSpeaker, type SpeakerContext } from "../../../src/reset/sound/speaker";
import { wait } from "../page";

const held = new Map<string, string>();
Object.assign(globalThis, { localStorage: { getItem: (k: string) => held.get(k) ?? null, setItem: (k: string, v: string) => { held.set(k, v); }, removeItem: (k: string) => { held.delete(k); } } });

// by ear: an even curve, 100 as it is, 0 silence
assert.equal(gainOf(100), 1);
assert.equal(gainOf(0), 0);
const dB = (level: number): number => 20 * Math.log10(gainOf(level));
for (let level = 10; level <= 100; level += 5) assert.ok(Math.abs(dB(level) - dB(level - 5) - 1.75) < 1e-9, `uneven at ${level}`);

interface Node { gain?: { value: number }; to: Node | null; buffer?: unknown }

/** A context that keeps what is joined to what, so that what a source is heard at can be followed to the way out. */
function graph() {
  const destination: Node = { to: null };
  const sources: Node[] = [];
  /** When each ramp ends, on the context's clock. */
  const ramps: number[] = [];
  const gainNode = () => {
    const node = {
      to: null as Node | null, connect(to: unknown) { node.to = to as Node; },
      gain: { value: 1, cancelScheduledValues: () => undefined, setValueAtTime: (v: number) => { node.gain.value = v; }, linearRampToValueAtTime: (v: number, t: number) => { node.gain.value = v; ramps.push(t); } },
    };
    return node;
  };
  const context: SpeakerContext = {
    state: "running", currentTime: 0, destination, createGain: gainNode,
    createBufferSource: () => {
      const source = { to: null as Node | null, buffer: null as unknown, loop: false, playbackRate: { value: 1 }, onended: null, start: () => { sources.push(source); }, stop: () => undefined,
        connect(to: unknown) { source.to = to as Node; } };
      return source;
    },
    decodeAudioData: async () => ({ duration: 2 }), resume: async () => undefined, suspend: async () => undefined,
  };
  const heard = (source: Node): number => {
    let gain = 1, node = source.to;
    for (; node && node !== destination; node = node.to) gain *= node.gain!.value;
    assert.equal(node, destination, "a source that never comes out");
    return gain;
  };
  /** What each of a one shot, a bed and a piece is heard at. */
  return { context, ramps, mix: () => sources.map((s) => +heard(s).toFixed(6)) };
}

async function playing() {
  const g = graph();
  const speaker = webSpeaker({ makeContext: () => g.context, fetchBytes: async () => new ArrayBuffer(8),
    page: { hidden: false, addEventListener: () => undefined }, mute: { get: () => true, set: () => undefined } });
  speaker.unlock();
  for (const [kind, recording] of [["shot", "crow"], ["bed", "wind"], ["music", "one"], ["press", "click"]] as const) await speaker.load(kind, recording);
  speaker.music("crow", () => undefined, 0, "shot");
  speaker.bed("wind", true);
  speaker.music("one", () => undefined);
  speaker.press("click", 1, 1);
  await wait();
  return { speaker, mix: g.mix };
}

const fixed = (n: number) => +n.toFixed(6);
/** The mix as it was before there were levels: the tap's slot, the bed's and the evening piece's. */
const TODAY = [1, fixed(10 ** (-12 / 20)), fixed(10 ** (-8 / 20)), 1];

{
  const d = await playing();
  assert.deepEqual(d.mix(), TODAY);
  assert.deepEqual(chosen(), {}, "a level nobody set is kept");
}
{
  choose("music", 100);
  choose("ambience", 100);
  choose("buttons", 100);
  assert.deepEqual((await playing()).mix(), TODAY);
}

// a level moves what is sounding, and only its own kind
{
  held.clear();
  const d = await playing();
  choose("music", 60);
  d.speaker.levels();
  assert.deepEqual(d.mix(), [TODAY[0], TODAY[1], fixed(TODAY[2]! * gainOf(60)), 1]);
  choose("ambience", 0);
  d.speaker.levels();
  assert.deepEqual(d.mix(), [0, 0, fixed(TODAY[2]! * gainOf(60)), 1]);
  choose("buttons", 40);
  d.speaker.levels();
  // and it holds for the next page
  assert.deepEqual((await playing()).mix(), [0, 0, fixed(TODAY[2]! * gainOf(60)), fixed(gainOf(40))]);
}

// Ambience's sample is heard at the bed's loudness, is no bed that sounds, and leaves the real one of its recording be
{
  held.clear();
  const g = graph();
  const speaker = webSpeaker({ makeContext: () => g.context, fetchBytes: async () => new ArrayBuffer(8),
    page: { hidden: false, addEventListener: () => undefined }, mute: { get: () => true, set: () => undefined } });
  speaker.unlock();
  for (const kind of ["taste", "bed"] as const) await speaker.load(kind, "small_fire");
  const sample = speaker.taste("small_fire", 200, 500)!;
  await wait();
  assert.deepEqual(g.mix(), [TODAY[1]]);
  assert.equal(speaker.sounding(), false, "a sample counted as a bed");
  speaker.bed("small_fire", true);
  sample.stop();
  assert.deepEqual(g.mix(), [0, TODAY[1]]);
}

// a sample of music is in over the time it is given, not the piece's own
{
  held.clear();
  const g = graph();
  const speaker = webSpeaker({ makeContext: () => g.context, fetchBytes: async () => new ArrayBuffer(8),
    page: { hidden: false, addEventListener: () => undefined }, mute: { get: () => true, set: () => undefined } });
  speaker.unlock();
  await speaker.load("music", "one");
  speaker.music("one", () => undefined, 300);
  assert.equal(g.ramps.at(-1), 0.3);
}

// only a step of five is a level
held.set("ashfall.prefs", JSON.stringify({ music: 62, others: -5 }));
assert.deepEqual(chosen(), {});

// a browser that kept the one level for the others starts both new ones from it, once
held.set("ashfall.prefs", JSON.stringify({ others: 40 }));
assert.deepEqual(chosen(), { ambience: 40, buttons: 40 });
choose("ambience", 70);
assert.deepEqual(JSON.parse(held.get("ashfall.prefs")!), { ambience: 70, buttons: 40 });
