// One device for the music's tests: its clock, what it keeps, and a speaker that only notes what it is asked.
import type { Chosen } from "../../../src/prefs/choices";
import { Playing } from "../../../src/reset/sound/playing";
import type { Sound } from "../../../src/reset/sound/pick";
import type { Speaker } from "../../../src/reset/sound/speaker";

export const SEC = 1000, MIN = 60 * SEC, HOUR = 60 * MIN;

export const sound = (id: string, plays: Sound["plays"], recordings: string[], more: Partial<Sound> = {}): Sound =>
  ({ sound: id, plays, recordings, place: null, keeps: [], caption: null, placed: null, ...more });
export const bed = sound("wind", "bed", ["wind"]);
export const tunes = sound("tunes", "music", ["one", "two", "three"]);
export const moods = sound("moods", "music", ["low", "lower"]);
export const lone = sound("lone", "music", ["solo"]);
export const hush = sound("dust", "silence", ["drip"], { keeps: ["wind"] });

export const flush = async () => { for (let i = 0; i < 6; i++) await null; };

interface Line { at: number; what: string }

/** One device: its clock and what it keeps last through every opening of the page. */
export function device(options: { draws?: number[]; lasts?: number; broken?: boolean } = {}) {
  const lasts = options.lasts ?? 3 * MIN, draws = [...(options.draws ?? [])];
  const stored = new Map<string, string>();
  const clock = { at: 1_000 * HOUR };
  const lines: Line[] = [];
  /** What the player has in the settings. */
  const picked: Chosen = {};
  const beds: string[] = [], fades: number[] = [];
  /** What the speaker was told of scenes, at each change, and the loads that are still on their way. */
  const unders: boolean[] = [], slow = new Map<string, Promise<void>>();

  /** What the speaker was asked for, and whether a one shot is sounding. */
  const music: string[] = [], shots: string[] = [];
  const out = { sounding: false };
  /** What a sample or a piece was asked to do, and when, in seconds since the device's first moment. */
  const ramps: string[] = [], timers: { due: number; fn: () => void }[] = [];
  const first = clock.at;
  const ramp = (what: string) => { ramps.push(`${what} @${(clock.at - first) / SEC}`); };
  /** The clock goes to `to`, with each timer that falls due run at its own moment. */
  function run(to: number) {
    for (;;) {
      timers.sort((a, b) => a.due - b.due);
      if (!timers.length || timers[0]!.due > to) break;
      const { due, fn } = timers.shift()!;
      clock.at = due;
      fn();
    }
    clock.at = to;
  }

  function open(sounds: Sound[] = [bed, tunes], missing: string[] = []) {
    const state = { hidden: false, muted: false, scene: false, sounds };
    let song: { left: number; done: () => void } | null = null;
    let shown: () => void = () => undefined;
    const speaker: Speaker = {
      unlock: () => undefined, levels: () => undefined, breathe: () => undefined, once: (r) => { shots.push(r); return () => undefined; }, press: () => undefined, sounding: () => out.sounding || beds.at(-1)?.endsWith(" on") === true,
      // today's speaker ends a piece that was cut off for over 30 s as sound comes back
      refresh: () => { if (!state.hidden && !state.muted && cutAt !== null) { if (clock.at - cutAt > 30 * SEC) end(); cutAt = null; } else if (state.hidden || state.muted) cutAt ??= clock.at; },
      load: async (_, r) => { await slow.get(r); return !missing.includes(r); },
      under: (scene) => { if (scene !== (unders.at(-1) ?? false)) unders.push(scene); },
      taste: (r, inMs, outMs) => { ramp(`${r} in ${inMs}`); return { stop: () => ramp(`${r} out ${outMs}`) }; },
      bed: (r, on) => { beds.push(`${r} ${on ? "on" : "off"}`); },
      music: (r, done, inMs) => {
        music.push(r);
        if (inMs !== undefined) ramp(`${r} in ${inMs}`);
        song = { left: lasts, done };
        return {
          stop: (ms) => { fades.push(ms ?? -1); if (inMs !== undefined) ramp(`${r} out ${ms}`); song = null; done(); },
          level: (to: number, ms: number) => ramp(`${r} level ${to.toFixed(2)} ${ms}`),
        };
      },
    };
    let cutAt: number | null = null;
    function end() { const over = song; song = null; over?.done(); }
    const playing = new Playing({
      speaker, mute: { get: () => !state.muted, set: (on) => { state.muted = !on; } },
      page: { get hidden() { return state.hidden; }, addEventListener: (_, fn) => { shown = fn; } },
      choices: () => picked, place: () => "town", scene: () => state.scene,
      now: () => clock.at, after: (fn, ms) => { timers.push({ due: clock.at + ms, fn }); }, draw: () => draws.shift() ?? 0.5,
      log: (line) => lines.push({ at: clock.at, what: line }),
      storage: () => {
        if (options.broken) throw new Error("no storage");
        return { getItem: (k) => stored.get(k) ?? null, setItem: (k, v) => { stored.set(k, v); } };
      },
      caption: () => undefined, captionsInTurn: () => undefined,
    });
    const page = {
      state,
      async draw(next = state.sounds) { state.sounds = next; playing.draw(next); await flush(); },
      async sample(kind: "music" | "others") { playing.sample(kind); await flush(); },
      async open(next: Sound[], lines: string[]) { await page.draw(next); playing.open(next, lines); await flush(); },
      show(lines: string[]) { playing.show(lines); },
      async tap() { playing.changed(true); await flush(); },
      async hide(hidden: boolean) { state.hidden = hidden; shown(); await flush(); },
      async mute(muted: boolean) { state.muted = muted; playing.changed(true); await flush(); },
      /** A second at a time, as the page's own timer goes. */
      async pass(ms: number) {
        for (let t = 0; t < ms; t += SEC) {
          run(clock.at + SEC);
          if (song && !state.hidden && !state.muted && (song.left -= SEC) <= 0) end();
          playing.tick();
          await flush();
        }
      },
    };
    return page;
  }

  const starts = () => lines.filter((l) => l.what.startsWith("event=music.start"));
  return {
    clock, lines, beds, unders, slow, fades, stored, picked, music, shots, ramps, open, starts,
    set sounding(on: boolean) { out.sounding = on; },
    /** A page opened, its first view taken, and tapped. */
    async visit(sounds?: Sound[]) { const page = open(sounds); await page.draw(); await page.tap(); return page; },
    heard: () => starts().map((l) => l.what.replace(/.*piece=/, "")),
    why: () => starts().map((l) => l.what.replace(/.*reason=(\S+).*/, "$1")),
    said: () => lines.map((l) => l.what.replace("event=music.", "")),
  };
}
