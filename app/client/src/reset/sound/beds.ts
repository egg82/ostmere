// The beds' numbers (SC62), for the owner's ear, and the one gain that every bed goes through, which eases under a scene.
import type { ContextLike, GainLike } from "../../audio/player";
import { ramper } from "../../audio/ramp";

/** The most beds that play at once. */
export const BEDS_MOST = 3;
/** A bed rises over this long and is gone over this long, so one that takes another's place crosses it. */
export const BED_FADE_MS = 4000;
/** Under a scene the beds are this much down, and take this long to get there and back. */
export const UNDER_DB = 6;
export const UNDER_MS = 6000;

export function underScene() {
  let context: ContextLike | null = null, node: GainLike | null = null, ramp = ramper(1);
  let eased = false;
  const level = () => (eased ? 10 ** (-UNDER_DB / 20) : 1);
  return {
    into(made: ContextLike, out: GainLike): GainLike {
      if (!node) {
        context = made;
        node = made.createGain();
        node.gain.value = level();
        ramp = ramper(level());
        node.connect(out);
      }
      return node;
    },
    set(scene: boolean): void {
      if (scene === eased) return;
      eased = scene;
      if (node) ramp(node.gain, level(), context!.currentTime, UNDER_MS / 1000);
    },
  };
}
