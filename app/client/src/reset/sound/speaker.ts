// The recordings, over today's player (audio/player.ts). That decodes the slots it is made with, so each recording has a
// player of its own on the page's one context, in the slot whose way of playing it wants. Hidden and muted are its too.
import type { ContextLike, Player } from "../../audio/player";
import { GRADE_S } from "../../scene/manifest";
import { BED_FADE_MS, underScene } from "./beds";
import { breath } from "./breath";
import { levels } from "./levels";
import { loading, type Kind, type LoadingDeps } from "./loading";

export type { Kind };

export interface Speaker {
  /** A tap: the browser lets sound start from one. Safe at every tap. */
  unlock(): void;
  /** Hidden or the switch may have changed. */
  refresh(): void;
  /** A level may have moved: what is sounding goes with it. */
  levels(): void;
  /** True once the recording is ready to play, false where it is missing. Settles after the first tap. */
  load(kind: Kind, recording: string): Promise<boolean>;
  once(recording: string): () => void;
  /** A press sound (SC87): a one-shot that takes no room among what sounds, so it keeps no sample or breath waiting. */
  press(recording: string, pitch: number, level: number): void;
  /** Comes in or goes over the beds' time, from the level it has. */
  bed(recording: string, on: boolean): void;
  /** A scene has the page, or has left it: the beds ease under it and come back. */
  under(scene: boolean): void;
  /** Plays to its end, then `ended`; `stop` fades it over `ms`, and it comes in over `inMs`, each else the grade's own
   * time. Null: it could not begin. `as`: a "shot" plays the same way, at the other sounds' level. */
  music(recording: string, ended: () => void, inMs?: number, as?: "music" | "shot"): { stop(ms?: number): void; level(to: number, ms: number): void } | null;
  /** Everything playing drops out for a breath and comes back. Muted, or with nothing playing: nothing. */
  breathe(): void;
  /** A bed or a one shot is sounding. */
  sounding(): boolean;
  /** A bed's recording that is no bed: in over `inMs`, and `stop` fades it over `outMs`. Null: it could not begin. */
  taste(recording: string, inMs: number, outMs: number): { stop(): void } | null;
}

export interface SpeakerContext extends ContextLike { readonly state: string }

export interface SpeakerDeps extends LoadingDeps { makeContext: () => SpeakerContext }

export function webSpeaker(deps: SpeakerDeps): Speaker {
  let context: SpeakerContext | null = null;
  let open: (made: SpeakerContext) => void = () => undefined;
  const opened = new Promise<SpeakerContext>((done) => { open = done; });
  const loops = new Map<string, ReturnType<Player["loop"]>>();
  const held = breath();
  const mix = levels();
  const under = underScene();
  const recordings = loading(deps, opened, held, mix, under);

  const allowed = () => deps.mute.get() && !deps.page.hidden;
  const wake = () => { if (context && context.state !== "running" && allowed()) void context.resume().catch(() => undefined); };

  return {
    unlock() {
      try {
        context ??= deps.makeContext();
        // a context made while muted would run, unheard; nothing else would stop it
        if (!allowed()) void context.suspend().catch(() => undefined);
        wake();
        open(context);
      } catch { /* a browser with no audio stays silent */ }
    },
    refresh() { recordings.refresh(); wake(); },
    levels: mix.move,
    sounding: () => context !== null && held.others(context.currentTime),
    load: recordings.load,
    once(recording) {
      const made = recordings.player("once", recording);
      if (!made || !allowed()) return () => undefined;
      const cut = made.play("tap");
      const drop = held.shot(context!.currentTime + recordings.seconds(recording));
      return () => { drop(); cut(); };
    },
    press(recording, pitch, level) {
      if (allowed()) recordings.player("once", recording)?.play("tap", pitch, 0, level);
    },
    bed(recording, on) {
      let loop = loops.get(recording);
      if (!loop) {
        const made = recordings.player("bed", recording)?.loop("wind");
        if (!made) return;
        loops.set(recording, loop = made);
      }
      loop.setLevel(on ? 1 : 0, BED_FADE_MS);
      held.bed(recording, on);
    },
    under: under.set,
    music(recording, ended, inMs = GRADE_S * 1000, as = "music") {
      const piece = recordings.player(as, recording)?.piece("evening");
      if (!piece) return null;
      let over = false, begun = false;
      const done = held.song();
      piece.onEnd(() => { over = true; done(); if (begun) ended(); });
      if (over) return null;
      begun = true;
      piece.setLevel(1, inMs);
      return { stop: (ms = GRADE_S * 1000) => { done(); piece.stop(ms); }, level: (to, ms) => piece.setLevel(to, ms) };
    },
    taste(recording, inMs, outMs) {
      const key = `taste:${recording}`;
      let loop = loops.get(key);
      if (!loop) {
        const made = recordings.player("taste", recording)?.loop("wind");
        if (!made) return null;
        loops.set(key, loop = made);
      }
      if (!allowed()) return null;
      loop.setLevel(1, inMs);
      return { stop: () => loop.setLevel(0, outMs) };
    },
    breathe() {
      if (context && allowed()) held.take(context.currentTime);
    },
  };
}
