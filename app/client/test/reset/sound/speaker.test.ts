// The speaker (SC62, SC65): the recordings over today's player, on a context that only counts.
import assert from "node:assert/strict";
import { webSpeaker, type SpeakerContext } from "../../../src/reset/sound/speaker";
import { wait } from "../page";

// the real speaker over today's player, on a context that only counts
{
  const played: string[] = [], gains: number[] = [];
  let suspended = 0;
  const param = () => ({ value: 1, cancelScheduledValues: () => undefined, setValueAtTime: () => undefined, linearRampToValueAtTime: (v: number) => { gains.push(v); } });
  const context: SpeakerContext = {
    state: "running", currentTime: 0, destination: null,
    createGain: () => ({ gain: param(), connect: () => undefined }),
    createBufferSource: () => {
      const source = { buffer: null as unknown, loop: false, playbackRate: { value: 1 }, connect: () => undefined, onended: null as (() => void) | null,
        start: () => { played.push(`${String(source.buffer)}${source.loop ? " looping" : ""}`); }, stop: () => undefined };
      return source;
    },
    // as a browser does, decoding takes the bytes it is given
    decodeAudioData: async (bytes) => { if (bytes.byteLength === 0) throw new Error("not audio"); structuredClone(bytes, { transfer: [bytes] }); return "buffer"; },
    resume: async () => undefined,
    suspend: async () => { suspended++; },
  };
  let made = 0, on = true;
  const asked: string[] = [];
  const page = { hidden: false, shown: [] as (() => void)[], addEventListener(_: string, fn: () => void) { this.shown.push(fn); } };
  const speaker = webSpeaker({
    makeContext: () => { made++; return context; },
    fetchBytes: async (r) => { asked.push(r); if (r === "gone") throw new Error("404"); return new ArrayBuffer(r === "broken" ? 0 : 8); },
    page, mute: { get: () => on, set: (next) => { on = next; } },
  });
  let settled = false;
  const early = speaker.load("shot", "crow").then((ready) => { settled = true; return ready; });
  await wait();
  assert.equal(settled, false, "nothing loads before the first tap");
  speaker.unlock();
  speaker.unlock();
  assert.equal(await early, true);
  assert.equal(suspended, 0);
  assert.equal(made, 1, "one context for the page");
  assert.equal(await speaker.load("bed", "wind"), true);
  assert.equal(await speaker.load("bed", "gone"), false);
  assert.equal(await speaker.load("music", "broken"), false);
  assert.equal(await speaker.load("music", "one"), true);
  // one file is asked for once, whichever ways it is played, and a missing one no more often
  for (const kind of ["shot", "bed", "music", "bed"] as const) {
    assert.equal(await speaker.load(kind, "gone"), false);
    assert.equal(await speaker.load(kind, "crow"), true);
  }
  assert.deepEqual([...asked].sort(), ["broken", "crow", "gone", "one", "wind"]);
  speaker.music("crow", () => undefined, 0, "shot");
  speaker.bed("wind", true);
  speaker.bed("gone", true);
  assert.ok(speaker.music("one", () => undefined));
  assert.equal(speaker.music("broken", () => undefined), null);
  assert.deepEqual(played, ["buffer", "buffer looping", "buffer"]);
  gains.length = 0;
  page.hidden = true;
  for (const fn of page.shown) fn();
  await wait(80);
  assert.ok(suspended > 0 && gains.length > 0 && gains.every((g) => g === 0), "hidden silences and suspends");
  speaker.music("crow", () => undefined, 0, "shot");
  assert.equal(speaker.music("one", () => undefined), null);
  assert.equal(played.length, 3, "nothing starts while hidden");
  page.hidden = false;
  on = false;
  speaker.refresh();
  speaker.music("crow", () => undefined, 0, "shot");
  assert.equal(played.length, 3, "nor while muted");
}

// opened while muted: the context made by the tap is put to rest
{
  let suspended = 0;
  const speaker = webSpeaker({
    makeContext: () => ({ state: "running", suspend: async () => { suspended++; }, resume: async () => undefined }) as SpeakerContext,
    fetchBytes: async () => new ArrayBuffer(1), page: { hidden: false, addEventListener: () => undefined }, mute: { get: () => false, set: () => undefined },
  });
  speaker.unlock();
  assert.equal(suspended, 1);
}

// a browser with no audio at all
{
  const speaker = webSpeaker({ makeContext: () => { throw new Error("none"); }, fetchBytes: async () => new ArrayBuffer(1), page: { hidden: false, addEventListener: () => undefined }, mute: { get: () => true, set: () => undefined } });
  speaker.unlock();
  assert.equal(speaker.music("crow", () => undefined, 0, "shot"), null);
  assert.equal(speaker.music("one", () => undefined), null);
}

// it turns everything down on the one way out, by its times, and only where something is playing
{
  const moves: string[] = [];
  const stops: unknown[] = [];
  let now = 0, on = true;
  const param = (to: unknown[]) => ({ value: 1, cancelScheduledValues: () => undefined,
    setValueAtTime: (v: number, t: number) => { to.push(`set ${v} ${+t.toFixed(2)}`); },
    linearRampToValueAtTime: (v: number, t: number) => { to.push(`ramp ${v} ${+t.toFixed(2)}`); } });
  const destination = {};
  const context: SpeakerContext = {
    state: "running", get currentTime() { return now; }, destination,
    createGain: () => {
      const mine: string[] = [];
      const gain = { gain: param(mine), connect: (to: unknown) => { if (to === destination) gain.gain = param(moves); } };
      return gain;
    },
    createBufferSource: () => ({ buffer: null, loop: false, playbackRate: { value: 1 }, connect: () => undefined, onended: null, start: () => undefined, stop: (when?: number) => { stops.push(when); } }),
    decodeAudioData: async () => ({ duration: 2 }),
    resume: async () => undefined, suspend: async () => undefined,
  };
  const speaker = webSpeaker({ makeContext: () => context, fetchBytes: async () => new ArrayBuffer(8),
    page: { hidden: false, addEventListener: () => undefined }, mute: { get: () => on, set: (next) => { on = next; } } });
  const breath = () => { moves.length = 0; speaker.breathe(); return [...moves]; };
  const down = () => [`set 1 ${now}`, `ramp 0 ${+(now + 0.08).toFixed(2)}`, `set 0 ${+(now + 2.98).toFixed(2)}`, `ramp 1 ${+(now + 3.88).toFixed(2)}`];
  assert.deepEqual(breath(), [], "before the first tap");
  speaker.unlock();
  for (const [kind, recording] of [["bed", "wind"], ["music", "one"], ["shot", "crow"]] as const) await speaker.load(kind, recording);
  assert.deepEqual(breath(), [], "nothing playing");
  speaker.bed("wind", true);
  assert.deepEqual(breath(), down());
  speaker.bed("wind", false);
  assert.deepEqual(breath(), []);
  const song = speaker.music("one", () => undefined)!;
  assert.deepEqual(breath(), down());
  stops.length = 0;
  song.stop(4000);
  assert.deepEqual(breath(), []);
  assert.deepEqual(stops, [now + 4], "a fade as long as it was asked for");
  speaker.music("crow", () => undefined, 0, "shot");
  now = 1.5;
  assert.deepEqual(breath(), down());
  now = 2.5;
  assert.deepEqual(breath(), [], "the one shot is over");
  speaker.music("crow", () => undefined, 0, "shot")!.stop(50);
  assert.deepEqual(breath(), [], "the one shot is cut");
  speaker.bed("wind", true);
  on = false;
  assert.deepEqual(breath(), [], "muted");
}
