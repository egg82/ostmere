// Sound (SC62 to SC65): each way of playing through a series of views, listing what plays, with every file there and with none.
import assert from "node:assert/strict";
import { captions, gapFor, inTurn, type Turn } from "../../src/reset/sound/caption";
import { FakeEl, fakeDocument, install } from "../fake-dom";
import { Playing } from "../../src/reset/sound/playing";
import { pick, type Sound } from "../../src/reset/sound/pick";
import { webSpeaker, type Speaker, type SpeakerContext } from "../../src/reset/sound/speaker";
import { wait } from "./page";

const sound = (id: string, plays: Sound["plays"], recordings: string[], more: Partial<Sound> = {}): Sound =>
  ({ sound: id, plays, recordings, place: null, keeps: [], caption: null, ...more });

const old = sound("old", "once", ["gull"], { caption: "Old." });
const birds = sound("birds", "once", ["crow", "wing"], { caption: "Ten calls." });
const wind = sound("wind", "bed", ["wind"]);
const rain = sound("rain", "bed", ["rain"], { caption: "Rain." });
const hum = sound("hum", "bed", ["hum"]);
const tunes = sound("tunes", "music", ["one", "two", "three"]);
const same = sound("tunes_again", "music", ["one", "two", "three"]);
const clamp = sound("clamp", "bed", ["clamp"], { place: "post" });
const axe = sound("axe", "once", ["axe"], { place: "post" });
const dust = sound("dust", "silence", ["drip"], { keeps: ["rain"] });
const fire = sound("fire", "once", ["big_fire"]);
const gull = sound("gull_again", "once", ["gull"], { caption: "Gull." });
const crow = sound("axe_again", "once", ["axe"]);
const ALL = [old, birds, wind, rain, hum, tunes, clamp, axe, dust, fire].flatMap((s) => s.recordings);

interface Run {
  log: string[];
  place: string;
  muted: boolean;
  hidden: boolean;
  stored: Map<string, string>;
  /** What a load waits for: the first tap. */
  tap: Promise<void>;
  open(): Playing;
  end(): void;
}

/** A speaker that throws when asked to play what it has no file of. */
function run(files: readonly string[]): Run {
  let ended: () => void = () => undefined;
  const there = (recording: string) => { if (!files.includes(recording)) throw new Error(`asked to play ${recording}, which isn't there`); };
  const made: Run = {
    log: [], place: "town", muted: false, hidden: false, stored: new Map(), tap: Promise.resolve(),
    open() {
      const speaker: Speaker = {
        unlock: () => undefined, refresh: () => undefined,
        load: async (_, recording) => { if (recording === "held_breath") made.log.push("fetch held_breath"); await made.tap; return files.includes(recording); },
        once: (r) => { there(r); made.log.push(`once ${r}`); return () => made.log.push(`cut ${r}`); },
        bed: (r, on) => { there(r); made.log.push(`bed ${r} ${on ? "on" : "off"}`); },
        music: (r, done) => { there(r); made.log.push(`music ${r}`); ended = done; return { stop: () => made.log.push(`stop ${r}`) }; },
        breathe: () => made.log.push("breath"),
      };
      return new Playing({
        speaker, mute: { get: () => !made.muted, set: (on) => { made.muted = !on; } },
        page: { get hidden() { return made.hidden; }, addEventListener: () => undefined },
        place: () => made.place,
        storage: () => ({ getItem: (k) => made.stored.get(k) ?? null, setItem: (k, v) => { made.stored.set(k, v); } }),
        caption: (words) => made.log.push(`caption ${words}`),
        captionsInTurn: (turns) => made.log.push(...turns.map((t) => `caption ${t.words}`)),
      });
    },
    end: () => ended(),
  };
  return made;
}

/** What one step brought, in any order. */
async function step(r: Run, act: () => void): Promise<string[]> {
  r.log.length = 0;
  act();
  await wait();
  return [...r.log].sort();
}

async function series(files: readonly string[]): Promise<string[][]> {
  const r = run(files);
  let playing = r.open();
  const out: string[][] = [];
  const views = async (sounds: Sound[]) => { out.push(await step(r, () => playing.draw(sounds))); };
  const does = async (act: () => void) => { out.push(await step(r, act)); };

  await views([old]);                                            // 0: a device's first list is old news
  await views([old, birds, wind, rain, hum, tunes]);             // 1: once, the first two beds, the first music
  await views([old, birds, wind, rain, hum, tunes]);             // 2: nothing again
  await does(() => r.end());                                     // 3: the next recording
  await does(() => r.end());                                     // 4
  await does(() => r.end());                                     // 5: round again
  await views([old, birds, wind, rain, same]);                   // 6: the same recordings carry on
  await views([clamp, axe, old, birds, wind, rain, same]);       // 7: a place that isn't up
  await does(() => { r.place = "post"; playing.changed(); });    // 8
  await does(() => { r.place = "town"; playing.changed(); });    // 9
  await views([dust, birds, fire, wind, rain, same]);            // 10: a silence, and what it keeps
  await views([birds, wind, rain, same]);                        // 11: it lifts; what arrived under it stays unplayed
  await does(() => { playing = r.open(); playing.draw([birds, wind, rain, same]); });   // 12: opened again
  await views([wind]);                                           // 13
  await does(() => { r.muted = true; playing.changed(); });      // 14
  await views([wind, birds]);                                    // 15: muted: the caption alone
  await does(() => { r.muted = false; playing.changed(); });     // 16: not replayed
  await views([wind]);                                           // 17
  await does(() => { r.hidden = true; playing.changed(); playing.draw([wind, birds]); });   // 18: hidden: nothing
  await does(() => { r.hidden = false; playing.changed(); });    // 19: shown: it starts
  return out;
}

const expected = [
  [],
  ["bed rain on", "bed wind on", "caption Rain.", "caption Ten calls.", "music one", "once crow", "once wing"],
  [],
  ["music two"],
  ["music three"],
  ["music one"],
  [],
  [],
  ["bed clamp on", "bed rain off", "once axe"],
  ["bed clamp off", "bed rain on", "cut axe"],
  ["bed drip on", "bed wind off", "cut crow", "cut wing", "stop one"],
  ["bed drip off", "bed wind on", "music one"],
  ["bed rain on", "bed wind on", "music one"],
  ["bed rain off", "stop one"],
  [],
  ["caption Ten calls."],
  [],
  [],
  [],
  ["caption Ten calls.", "once crow", "once wing"],
];
assert.deepEqual(await series(ALL), expected);

// with no sound files at all: the captions, and nothing asked of the speaker
assert.deepEqual(await series([]), expected.map((s) => s.filter((l) => l.startsWith("caption"))));
// a missing recording is passed over and the others play
const without = await series(ALL.filter((f) => f !== "two" && f !== "wind" && f !== "crow"));
assert.deepEqual(without[1], ["bed rain on", "caption Rain.", "caption Ten calls.", "music one", "once wing"]);
assert.deepEqual(without[3], ["music three"]);

// a bed with no pick still takes one of the two places, and a recording two records want plays once
assert.deepEqual(pick([sound("a", "bed", []), wind, rain], "town").looping.map((s) => s.sound), ["a", "wind"]);
{
  const r = run(ALL), playing = r.open();
  await step(r, () => playing.draw([]));
  assert.deepEqual(await step(r, () => playing.draw([wind, sound("gust", "once", ["wind"])])), ["bed wind on"]);
  await step(r, () => playing.draw([]));
  assert.deepEqual(await step(r, () => playing.draw([sound("x", "once", ["crow"]), sound("y", "once", ["crow"])])), ["once crow"]);
}

// as the page opens, of the once sounds new since the list was last kept only the last plays, its caption first and the
// others' after it in turn; a bed's caption is not one of them; once it is open each plays as it comes
{
  const r = run(ALL);
  r.stored.set("ashfall.reset.sounds", "[]");
  const playing = r.open();
  r.log.length = 0;
  playing.draw([old, birds, rain, sound("bell", "once", ["axe"]), fire]);
  await wait();
  assert.deepEqual(r.log, ["caption Rain.", "caption Old.", "caption Ten calls.", "bed rain on", "once big_fire"]);
  assert.deepEqual(await step(r, () => playing.draw([rain, gull, crow])), ["caption Gull.", "once axe", "once gull"]);
}
// a caption waits for the one before it to have been read, and one that has left the view by its turn is left out
{
  const shown: string[] = [], waiting: (() => void)[] = [], ms: number[] = [];
  let there = true;
  const turn = (words: string, listed = () => true): Turn => ({ words, listed });
  inTurn([turn("One."), turn("Two.", () => there), turn("Three.")], (w) => shown.push(w), (next, after) => { waiting.push(next); ms.push(after); });
  assert.deepEqual(shown, ["One."]);
  there = false;
  waiting.shift()!();
  assert.deepEqual(shown, ["One.", "Three."]);
  assert.ok(ms.every((t) => t >= 3500), "each long enough to read");
}

// before the first tap: what arrives muted stays unplayed, and what has left the list by the tap isn't played
for (const muted of [true, false]) {
  const r = run(ALL), playing = r.open();
  let release: () => void = () => undefined;
  r.tap = new Promise((done) => { release = done; });
  playing.draw([]);
  r.muted = muted;
  playing.draw([fire]);
  if (!muted) playing.draw([]);
  r.muted = false;
  assert.deepEqual(await step(r, () => { playing.changed(); release(); }), [], muted ? "muted" : "gone");
}
{
  const r = run(ALL), playing = r.open();
  let release: () => void = () => undefined;
  r.tap = new Promise((done) => { release = done; });
  playing.draw([]);
  playing.draw([fire]);
  assert.deepEqual(await step(r, release), ["once big_fire"]);
}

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
  const early = speaker.load("once", "crow").then((ready) => { settled = true; return ready; });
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
  for (const kind of ["once", "bed", "music", "bed"] as const) {
    assert.equal(await speaker.load(kind, "gone"), false);
    assert.equal(await speaker.load(kind, "crow"), true);
  }
  assert.deepEqual([...asked].sort(), ["broken", "crow", "gone", "one", "wind"]);
  speaker.once("crow");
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
  speaker.once("crow");
  assert.equal(speaker.music("one", () => undefined), null);
  assert.equal(played.length, 3, "nothing starts while hidden");
  page.hidden = false;
  on = false;
  speaker.refresh();
  speaker.once("crow");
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
  speaker.once("crow")();
  assert.equal(speaker.music("one", () => undefined), null);
}

// the held breath is an effect in the page: nothing is fetched for it, and muted it does nothing
for (const muted of [false, true]) {
  const r = run(ALL), playing = r.open();
  await step(r, () => playing.draw([]));
  r.muted = muted;
  assert.deepEqual(await step(r, () => playing.draw([sound("moths", "once", ["held_breath"])])), muted ? [] : ["breath"]);
}

// it turns everything down on the one way out, by its times, and only where something is playing
{
  const moves: string[] = [];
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
    createBufferSource: () => ({ buffer: null, loop: false, playbackRate: { value: 1 }, connect: () => undefined, onended: null, start: () => undefined, stop: () => undefined }),
    decodeAudioData: async () => ({ duration: 2 }),
    resume: async () => undefined, suspend: async () => undefined,
  };
  const speaker = webSpeaker({ makeContext: () => context, fetchBytes: async () => new ArrayBuffer(8),
    page: { hidden: false, addEventListener: () => undefined }, mute: { get: () => on, set: (next) => { on = next; } } });
  const breath = () => { moves.length = 0; speaker.breathe(); return [...moves]; };
  const down = () => [`set 1 ${now}`, `ramp 0 ${+(now + 0.08).toFixed(2)}`, `set 0 ${+(now + 2.98).toFixed(2)}`, `ramp 1 ${+(now + 3.88).toFixed(2)}`];
  assert.deepEqual(breath(), [], "before the first tap");
  speaker.unlock();
  for (const [kind, recording] of [["bed", "wind"], ["music", "one"], ["once", "crow"]] as const) await speaker.load(kind, recording);
  assert.deepEqual(breath(), [], "nothing playing");
  speaker.bed("wind", true);
  assert.deepEqual(breath(), down());
  speaker.bed("wind", false);
  assert.deepEqual(breath(), []);
  const song = speaker.music("one", () => undefined)!;
  assert.deepEqual(breath(), down());
  song.stop();
  assert.deepEqual(breath(), []);
  speaker.once("crow");
  now = 1.5;
  assert.deepEqual(breath(), down());
  now = 2.5;
  assert.deepEqual(breath(), [], "the one shot is over");
  speaker.once("crow")();
  assert.deepEqual(breath(), [], "the one shot is cut");
  speaker.bed("wind", true);
  on = false;
  assert.deepEqual(breath(), [], "muted");
}

// the caption's gap: above the lowest controls, in its own column only, and where they fill the page, the least of them
const column = { left: 50, right: 310 };
assert.equal(gapFor(40, column, 600, []), 556);
assert.equal(gapFor(40, column, 600, [{ top: 540, bottom: 600, left: 0, right: 360 }]), 500);
assert.equal(gapFor(40, column, 600, [{ top: 540, bottom: 600, left: 0, right: 40 }]), 556);
// a foot is kept clear before a control is
assert.equal(gapFor(40, column, 100, [{ top: 60, bottom: 100, left: 0, right: 360, weight: 1000 }, { top: 0, bottom: 60, left: 0, right: 360 }]), 20);
assert.equal(gapFor(40, column, 100, [{ top: 0, bottom: 30, left: 0, right: 360 }, { top: 40, bottom: 100, left: 0, right: 360 }]), 28);

// a caption never lies over the store's line or the newest words of the strip, whatever controls that costs it
install();
Object.assign(globalThis, { addEventListener: () => undefined });
Object.assign(fakeDocument.documentElement, { clientHeight: 600 });
const at = (tag: string, name: string, top: number, height: number): FakeEl => {
  const node = new FakeEl(tag);
  node.className = name;
  node.rect = { top, height, bottom: top + height, left: 0, right: 360, width: 360 };
  return node;
};
const lines = at("div", "lines", 440, 160), strip = at("div", "strip", 440, 160);
lines.append(at("p", "said", 440, 60), at("p", "said", 500, 100));
strip.append(lines);
fakeDocument.body.replaceChildren(at("button", "card", 0, 440), at("button", "low-line", 400, 40), strip);
const said = captions(), words = said.node as unknown as FakeEl;
words.rect = { top: 0, height: 40, bottom: 40, left: 50, right: 310, width: 260 };
words.append(new FakeEl("p"));
said.place();
const top = parseFloat(words.style["top"]!);
assert.ok(top + 40 <= 400 || (top >= 440 && top + 40 <= 500), `over the store's line or the newest words at ${top}`);
fakeDocument.body.replaceChildren();
