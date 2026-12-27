// A fire's light over a picture varies as today's does (scene/flicker.ts), and is steady for whoever wants no movement.
import { Clock, FLICKER_HZ } from "../../scene/flicker";
import { reducedMotion } from "../../ui/dom";
import { join, leave } from "../motion/beat";

/** How far a light dips: tools/scene/draw/parts.py's FLICKER. */
export const DIPS = 0.22;
type Light = { readonly style: { opacity: string }; readonly isConnected: boolean };

/** The lights of one picture. `show` is given anew each time it is drawn, and they end with the picture they were in. */
export class Lights {
  private turn: (() => number | null) | null = null;
  private readonly clock = new Clock();

  show(lights: readonly Light[]): void {
    if (this.turn) leave(this.turn);
    this.turn = null;
    if (lights.length === 0) return;
    const turn = (): number | null => {
      if (!lights[0]?.isConnected) return null;
      const reduced = reducedMotion();
      this.clock.advance(1 / FLICKER_HZ, reduced);
      lights.forEach((light, n) => { light.style.opacity = String(this.clock.level(n, DIPS, reduced)); });
      return 0;
    };
    this.turn = turn;
    turn();
    join(turn);
  }
}
