// The recordings' players: one for each way a recording is played, made and decoded once the first tap has given a context.
import type { SoundSwitch } from "../../audio/mute";
import { bindSilence, type PageLike } from "../../audio/page";
import { createPlayer, type ContextLike, type Player } from "../../audio/player";
import { BEDS, PIECES, SLOTS } from "../../audio/slots";
import type { underScene } from "./beds";
import type { Breath } from "./breath";
import type { levels } from "./levels";

/** A taste is a bed's recording for a sample: a player of its own, so that the bed of that recording is left be. */
export type Kind = "press" | "bed" | "music" | "shot" | "taste";

export interface LoadingDeps {
  fetchBytes: (recording: string) => Promise<ArrayBuffer>;
  page: PageLike;
  mute: SoundSwitch;
}

/** Each way of playing has today's gain: a press the tap's, a bed and the music theirs. */
function slotsFor(kind: Kind, asset: string) {
  return {
    slots: kind === "press" ? { ...SLOTS, tap: { ...SLOTS.tap, asset } } : SLOTS,
    beds: kind === "bed" || kind === "taste" ? { ...BEDS, wind: { ...BEDS.wind, asset } } : BEDS,
    // a sound that plays once is played as a piece is, at a one-shot's gain
    pieces: kind === "music" ? { evening: { ...PIECES.evening, asset } } : kind === "shot" ? { evening: { asset, gain: 1, pitch: 1 } } : PIECES,
  };
}

export function loading(deps: LoadingDeps, opened: Promise<ContextLike>, held: Breath, mix: ReturnType<typeof levels>, under: ReturnType<typeof underScene>) {
  const players = new Map<string, Player>();
  const loads = new Map<string, Promise<boolean>>();
  const refreshes: (() => void)[] = [];
  const files = new Map<string, Promise<ArrayBuffer>>();
  const seconds = new Map<string, number>();

  /** One request a recording, a missing one too. A copy each time: decoding takes the buffer it is given. */
  async function fetchOnce(recording: string): Promise<ArrayBuffer> {
    let file = files.get(recording);
    if (!file) files.set(recording, file = deps.fetchBytes(recording));
    return (await file).slice(0);
  }

  async function make(kind: Kind, recording: string): Promise<boolean> {
    const c = await opened;
    const level = mix.into(c, kind === "music" ? "music" : kind === "press" ? "buttons" : "ambience", held.into(c));
    const destination = kind === "bed" ? under.into(c, level) : level;
    let ready = false;
    const player = createPlayer({
      ...slotsFor(kind, recording),
      fetchBytes: fetchOnce,
      makeContext: () => ({
        get currentTime() { return c.currentTime; }, destination,
        createGain: () => c.createGain(), createBufferSource: () => c.createBufferSource(),
        decodeAudioData: async (bytes) => {
          const buffer = await c.decodeAudioData(bytes);
          ready = true;
          seconds.set(recording, (buffer as { duration: number }).duration);
          return buffer;
        },
        resume: () => c.resume(), suspend: () => c.suspend(),
      }),
    });
    refreshes.push(bindSilence(player, deps.page, deps.mute));
    players.set(`${kind}:${recording}`, player);
    await player.start();
    return ready;
  }

  return {
    player: (kind: Kind, recording: string) => players.get(`${kind}:${recording}`),
    /** How long a decoded recording is. */
    seconds: (recording: string) => seconds.get(recording)!,
    refresh() { for (const refresh of refreshes) refresh(); },
    load(kind: Kind, recording: string): Promise<boolean> {
      const key = `${kind}:${recording}`;
      let load = loads.get(key);
      if (!load) loads.set(key, load = make(kind, recording).catch(() => false));
      return load;
    },
  };
}
