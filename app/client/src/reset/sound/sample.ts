// What a level let go gives to hear where nothing of its kind is playing (SC65): the knock of a tap, or a few seconds of
// the piece that would come next. A sample is no piece: it is not heard, and starts no gap and ends none.
import type { Speaker } from "./speaker";

/** About this long of the piece. */
const SAMPLE_MS = 8000;
/** The sound map's slot for a tap; silent until a recording is picked for it. */
const KNOCK = "tap";

export function sampler(speaker: Speaker, now: () => number, wanted: () => boolean) {
  let live: { stop(): void; until: number } | null = null;
  /** Which asking this is: a later one, or a stop, leaves an earlier load unplayed. */
  let asked = 0;
  const stop = (): void => {
    asked++;
    live?.stop();
    live = null;
  };
  return {
    stop,
    async knock(): Promise<void> {
      if (await speaker.load("once", KNOCK) && wanted()) speaker.once(KNOCK);
    },
    /** The first of `recordings` that there is. */
    async piece(recordings: readonly string[]): Promise<void> {
      stop();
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
      if (live && now() >= live.until) stop();
    },
  };
}
