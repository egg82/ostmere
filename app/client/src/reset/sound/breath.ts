// The held breath (piece held_breath), which is no recording but an effect: everything playing drops out and comes back.
// Every player plays into the one gain made here, and what is playing is counted here.
import type { ContextLike, GainLike } from "../../audio/player";

export const HELD_BREATH = "held_breath";
/** The times its sheet row gives it. */
const BREATH_S = { down: 0.08, silent: 2.9, back: 0.9 };

export type Breath = ReturnType<typeof breath>;

export function breath() {
  let out: GainLike | null = null;
  const beds = new Set<string>();
  const shots = new Set<{ until: number }>();
  let songs = 0;
  const others = (now: number): boolean => beds.size > 0 || [...shots].some((s) => s.until > now);
  return {
    into(context: ContextLike): GainLike {
      if (!out) (out = context.createGain()).connect(context.destination);
      return out;
    },
    bed(recording: string, on: boolean): void {
      if (on) beds.add(recording); else beds.delete(recording);
    },
    /** A one-shot that ends at `until` on the context's clock. Returns what takes it off early. */
    shot(until: number): () => void {
      const shot = { until };
      shots.add(shot);
      return () => { shots.delete(shot); };
    },
    /** A piece of music has started. Returns what says it is over, safe to call again. */
    song(): () => void {
      let over = false;
      songs++;
      return () => { if (!over) songs--; over = true; };
    },
    /** A bed or a one shot, music apart. */
    others,
    /** With nothing playing: nothing. */
    take(now: number): void {
      if (!out || (songs === 0 && !others(now))) return;
      const { gain } = out, { down, silent, back } = BREATH_S;
      gain.cancelScheduledValues(now);
      gain.setValueAtTime(gain.value, now);
      gain.linearRampToValueAtTime(0, now + down);
      gain.setValueAtTime(0, now + down + silent);
      gain.linearRampToValueAtTime(1, now + down + silent + back);
    },
  };
}
