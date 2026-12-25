// The recordings, over today's player (audio/player.ts). That decodes the slots it is made with, so each recording has a
// player of its own on the page's one context, in the slot whose way of playing it wants. Hidden and muted are its too.
import { FIRE_CATCH_MS, WIND_FADE_MS } from "../../audio/bed";
import type { SoundSwitch } from "../../audio/mute";
import { bindSilence, type PageLike } from "../../audio/page";
import { createPlayer, type ContextLike, type Player } from "../../audio/player";
import { BEDS, PIECES, SLOTS } from "../../audio/slots";
import { GRADE_S } from "../../scene/manifest";

export type Kind = "once" | "bed" | "music";

export interface Speaker {
  /** A tap: the browser lets sound start from one. Safe at every tap. */
  unlock(): void;
  /** Hidden or the switch may have changed. */
  refresh(): void;
  /** True once the recording is ready to play, false where it is missing. Settles after the first tap. */
  load(kind: Kind, recording: string): Promise<boolean>;
  once(recording: string): () => void;
  bed(recording: string, on: boolean): void;
  /** Plays to its end, then `ended`. Null: it could not begin. */
  music(recording: string, ended: () => void): { stop(): void } | null;
}

export interface SpeakerContext extends ContextLike { readonly state: string }

export interface SpeakerDeps {
  makeContext: () => SpeakerContext;
  fetchBytes: (recording: string) => Promise<ArrayBuffer>;
  page: PageLike;
  mute: SoundSwitch;
}

/** Each way of playing has today's gain: a one-shot the tap's, a bed and the music theirs. */
function slotsFor(kind: Kind, asset: string) {
  return {
    slots: kind === "once" ? { ...SLOTS, tap: { ...SLOTS.tap, asset } } : SLOTS,
    beds: kind === "bed" ? { ...BEDS, wind: { ...BEDS.wind, asset } } : BEDS,
    pieces: kind === "music" ? { evening: { ...PIECES.evening, asset } } : PIECES,
  };
}

export function webSpeaker(deps: SpeakerDeps): Speaker {
  let context: SpeakerContext | null = null;
  let open: () => void = () => undefined;
  const opened = new Promise<void>((done) => { open = done; });
  const players = new Map<string, Player>();
  const loads = new Map<string, Promise<boolean>>();
  const loops = new Map<string, ReturnType<Player["loop"]>>();
  const refreshes: (() => void)[] = [];
  const files = new Map<string, Promise<ArrayBuffer>>();

  /** One request a recording, a missing one too. A copy each time: decoding takes the buffer it is given. */
  async function fetchOnce(recording: string): Promise<ArrayBuffer> {
    let file = files.get(recording);
    if (!file) files.set(recording, file = deps.fetchBytes(recording));
    return (await file).slice(0);
  }

  async function make(kind: Kind, recording: string): Promise<boolean> {
    await opened;
    const c = context!;
    let ready = false;
    const player = createPlayer({
      ...slotsFor(kind, recording),
      fetchBytes: fetchOnce,
      makeContext: () => ({
        get currentTime() { return c.currentTime; }, destination: c.destination,
        createGain: () => c.createGain(), createBufferSource: () => c.createBufferSource(),
        decodeAudioData: async (bytes) => { const buffer = await c.decodeAudioData(bytes); ready = true; return buffer; },
        resume: () => c.resume(), suspend: () => c.suspend(),
      }),
    });
    refreshes.push(bindSilence(player, deps.page, deps.mute));
    players.set(`${kind}:${recording}`, player);
    await player.start();
    return ready;
  }

  const player = (kind: Kind, recording: string) => players.get(`${kind}:${recording}`);
  const allowed = () => deps.mute.get() && !deps.page.hidden;
  const wake = () => { if (context && context.state !== "running" && allowed()) void context.resume().catch(() => undefined); };

  return {
    unlock() {
      try {
        context ??= deps.makeContext();
        // a context made while muted would run, unheard; nothing else would stop it
        if (!allowed()) void context.suspend().catch(() => undefined);
        wake();
        open();
      } catch { /* a browser with no audio stays silent */ }
    },
    refresh() { for (const refresh of refreshes) refresh(); wake(); },
    load(kind, recording) {
      const key = `${kind}:${recording}`;
      let load = loads.get(key);
      if (!load) loads.set(key, load = make(kind, recording).catch(() => false));
      return load;
    },
    once: (recording) => player("once", recording)?.play("tap") ?? (() => undefined),
    bed(recording, on) {
      let loop = loops.get(recording);
      if (!loop) {
        const made = player("bed", recording)?.loop("wind");
        if (!made) return;
        loops.set(recording, loop = made);
      }
      loop.setLevel(on ? 1 : 0, on ? WIND_FADE_MS : FIRE_CATCH_MS);
    },
    music(recording, ended) {
      const piece = player("music", recording)?.piece("evening");
      if (!piece) return null;
      let over = false, begun = false;
      piece.onEnd(() => { over = true; if (begun) ended(); });
      if (over) return null;
      begun = true;
      piece.setLevel(1, GRADE_S * 1000);
      return { stop: () => piece.stop(GRADE_S * 1000) };
    },
  };
}
