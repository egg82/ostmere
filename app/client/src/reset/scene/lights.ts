// A fire's light over a picture varies as today's does (scene/flicker.ts), and is steady for whoever wants no movement.
import { Clock, FLICKER_HZ } from "../../scene/flicker";
import { reducedMotion } from "../../ui/dom";

/** How far a light dips: tools/scene/draw/parts.py's FLICKER. */
export const DIPS = 0.22;
type Light = { readonly style: { opacity: string }; readonly isConnected: boolean };

/** The lights of one picture. `show` is given anew each time it is drawn, and they end with the picture they were in. */
export class Lights {
  private timer = 0;
  private readonly clock = new Clock();

  show(lights: readonly Light[]): void {
    window.clearTimeout(this.timer);
    if (lights.length === 0) return;
    const turn = (): void => {
      const reduced = reducedMotion();
      this.clock.advance(1 / FLICKER_HZ, reduced);
      lights.forEach((light, n) => { light.style.opacity = String(this.clock.level(n, DIPS, reduced)); });
      this.timer = window.setTimeout(() => { if (lights[0]?.isConnected) turn(); }, 1000 / FLICKER_HZ);
    };
    turn();
  }
}
