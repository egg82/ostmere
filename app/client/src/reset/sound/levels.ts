// The three levels (SC65): Music; Ambience, which is every bed and every sound that plays once with a scene or a line; and
// Buttons, the presses. Each is a gain of its own between the recordings' players and the one way out. What the player picked is kept by prefs/.
import type { ContextLike, GainLike } from "../../audio/player";
import { chosen } from "../../prefs/choices";

export type LevelKind = "music" | "ambience" | "buttons";

/** An even curve by ear. */
const DB_A_STEP = 0.35;
/** How long a level takes to get where it was dragged: long enough to make no click. */
const MOVE_S = 0.05;

/** 100 is the mix as it is, 0 silence. */
export const gainOf = (level: number): number => (level === 0 ? 0 : 10 ** ((level - 100) * DB_A_STEP / 20));

export const levelOf = (kind: LevelKind): number => chosen()[kind] ?? 100;

export function levels() {
  const gains = new Map<LevelKind, GainLike>();
  let context: ContextLike | null = null;
  return {
    into(made: ContextLike, kind: LevelKind, out: GainLike): GainLike {
      context = made;
      let gain = gains.get(kind);
      if (!gain) {
        gains.set(kind, gain = made.createGain());
        gain.gain.value = gainOf(levelOf(kind));
        gain.connect(out);
      }
      return gain;
    },
    /** A level may have moved. */
    move(): void {
      for (const [kind, { gain }] of gains) {
        const t = context!.currentTime;
        gain.cancelScheduledValues(t);
        gain.setValueAtTime(gain.value, t);
        gain.linearRampToValueAtTime(gainOf(levelOf(kind)), t + MOVE_S);
      }
    },
  };
}
