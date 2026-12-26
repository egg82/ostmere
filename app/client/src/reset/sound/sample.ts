// What a level let go gives to hear where nothing of its kind is playing (SC65): a little of a small fire for Other sounds,
// or a few seconds of the piece that would come next. A sample is no bed and no piece: it takes no place and ends none, it
// is not heard, and starts no gap and ends none.
import type { Speaker } from "./speaker";

/** About this long of the piece. */
const SAMPLE_MS = 8000;
const FIRE = "small_fire";
/** From its start to silence, and how long it takes to come and to go. */
const FIRE_MS = { all: 2000, in: 200, out: 500 };

export type After = (fn: () => void, ms: number) => void;

export function sampler(speaker: Speaker, now: () => number, after: After, wanted: () => boolean) {
  let live: { stop(): void; until: number } | null = null;
  let fire: { stop(): void } | null = null;
  /** Which asking this is: a later one, or a stop, leaves an earlier load unplayed. */
  let asked = 0, askedFire = 0;
  const stopPiece = (): void => {
    asked++;
    live?.stop();
    live = null;
  };
  const stopFire = (): void => {
    askedFire++;
    fire?.stop();
    fire = null;
  };
  return {
    stopPiece,
    stop(): void {
      stopPiece();
      stopFire();
    },
    /** None where a bed or a one shot can be heard. */
    async fire(): Promise<void> {
      stopFire();
      const mine = askedFire;
      if (!await speaker.load("taste", FIRE) || mine !== askedFire || !wanted() || speaker.sounding()) return;
      const made = speaker.taste(FIRE, FIRE_MS.in, FIRE_MS.out);
      if (!made) return;
      fire = made;
      after(() => { if (fire === made) stopFire(); }, FIRE_MS.all - FIRE_MS.out);
    },
    /** The first of `recordings` that there is. */
    async piece(recordings: readonly string[]): Promise<void> {
      stopPiece();
      const mine = asked;
      for (const recording of recordings) {
        if (!await speaker.load("music", recording)) continue;
        if (mine !== asked || !wanted()) return;
        const made = speaker.music(recording, () => undefined);
        if (made) live = { stop: () => made.stop(), until: now() + SAMPLE_MS };
        return;
      }
    },
    /** Each second. */
    tick(): void {
      if (live && now() >= live.until) stopPiece();
    },
  };
}
