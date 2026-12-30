// Sound (SC62 to SC65): each way of playing through a series of views, listing what plays, with every file there and with none.
import assert from "node:assert/strict";
import { Playing } from "../../../src/reset/sound/playing";
import { pick, type Sound } from "../../../src/reset/sound/pick";
import type { Speaker } from "../../../src/reset/sound/speaker";
import { wait } from "../page";

const sound = (id: string, plays: Sound["plays"], recordings: string[], more: Partial<Sound> = {}): Sound =>
  ({ sound: id, plays, recordings, place: null, keeps: [], caption: null, placed: null, ...more });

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
}

/** A speaker that throws when asked to play what it has no file of. */
function run(files: readonly string[]): Run {
  const there = (recording: string) => { if (!files.includes(recording)) throw new Error(`asked to play ${recording}, which isn't there`); };
  const made: Run = {
    log: [], place: "town", muted: false, hidden: false, stored: new Map(), tap: Promise.resolve(),
    open() {
      const speaker: Speaker = {
        unlock: () => undefined, refresh: () => undefined,
        load: async (_, recording) => { if (recording === "held_breath") made.log.push("fetch held_breath"); await made.tap; return files.includes(recording); },
        press: () => undefined,
        bed: (r, on) => { there(r); made.log.push(`bed ${r} ${on ? "on" : "off"}`); },
        music: (r, _ended, _inMs, as) => {
          there(r);
          const [starts, stops] = as === "shot" ? ["once", "cut"] : ["music", "stop"];
          made.log.push(`${starts} ${r}`);
          return { stop: () => made.log.push(`${stops} ${r}`), level: () => undefined };
        },
        levels: () => undefined, under: () => undefined, sounding: () => false, taste: () => null, breathe: () => made.log.push("breath"),
      };
      return new Playing({ choices: () => ({}),
        speaker, mute: { get: () => !made.muted, set: (on) => { made.muted = !on; } },
        page: { get hidden() { return made.hidden; }, addEventListener: () => undefined },
        place: () => made.place,
        // when a piece of music starts is music.test.ts's: here no time passes, and nothing is tapped
        now: () => 0, after: () => undefined, draw: () => 0, scene: () => false, log: () => undefined,
        storage: () => ({ getItem: (k) => made.stored.get(k) ?? null, setItem: (k, v) => { made.stored.set(k, v); } }),
        caption: (words) => made.log.push(`caption ${words}`),
        captionsInTurn: (turns) => made.log.push(...turns.map((t) => `caption ${t.words}`)),
      });
    },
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
  await views([old, birds, wind, rain, hum, tunes]);             // 1: once, the first three beds, the first music
  await views([old, birds, wind, rain, hum, tunes]);             // 2: nothing again
  await views([old, birds, wind, rain, same]);                   // 3: the same recordings under another name
  await views([clamp, axe, old, birds, wind, rain, same]);       // 4: a place that isn't up
  await does(() => { r.place = "post"; playing.changed(); });    // 5
  await does(() => { r.place = "town"; playing.changed(); });    // 6
  await views([dust, birds, fire, wind, rain, same]);            // 7: a silence, and what it keeps
  await views([birds, wind, rain, same]);                        // 8: it lifts; what arrived under it stays unplayed
  await does(() => { playing = r.open(); playing.draw([birds, wind, rain, same]); });   // 9: opened again
  await views([wind]);                                           // 10
  await does(() => { r.muted = true; playing.changed(); });      // 11
  await views([wind, birds]);                                    // 12: muted: the caption alone
  await does(() => { r.muted = false; playing.changed(); });     // 13: not replayed
  await views([wind]);                                           // 14
  await does(() => { r.hidden = true; playing.changed(); playing.draw([wind, birds]); });   // 15: hidden: nothing
  await does(() => { r.hidden = false; playing.changed(); });    // 16: shown: it starts
  return out;
}

const expected = [
  [],
  ["bed hum on", "bed rain on", "bed wind on", "caption Rain.", "caption Ten calls.", "once crow", "once wing"],
  [],
  ["bed hum off"],
  [],
  ["bed clamp on", "once axe"],
  ["bed clamp off", "cut axe"],
  ["bed drip on", "bed wind off", "cut crow", "cut wing"],
  ["bed drip off", "bed wind on"],
  ["bed rain on", "bed wind on"],
  ["bed rain off"],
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
assert.deepEqual(without[1], ["bed hum on", "bed rain on", "caption Rain.", "caption Ten calls.", "once wing"]);

// a bed with no pick still takes one of the four places, and a recording two records want plays once
assert.deepEqual(pick([sound("a", "bed", []), wind, rain, hum, sound("b", "bed", ["b"])], "town").looping.map((s) => s.sound), ["a", "wind", "rain", "hum"]);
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
  assert.deepEqual(r.log, ["caption Rain.", "caption Old.", "caption Ten calls.", "once big_fire", "bed rain on"]);
  assert.deepEqual(await step(r, () => playing.draw([rain, gull, crow])), ["caption Gull.", "once axe", "once gull"]);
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

// the held breath is an effect in the page: nothing is fetched for it, and muted it does nothing
for (const muted of [false, true]) {
  const r = run(ALL), playing = r.open();
  await step(r, () => playing.draw([]));
  r.muted = muted;
  assert.deepEqual(await step(r, () => playing.draw([sound("moths", "once", ["held_breath"])])), muted ? [] : ["breath"]);
}
