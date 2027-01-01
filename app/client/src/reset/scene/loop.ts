// A drawing that moves (Piece.loop): its frames stand in one place and one shows at a time, by the clock, so that a picture
// drawn again goes on where it was. For whoever wants no movement it is the one drawing that is made for them.
import type { Wire } from "../../api/reset";
import { reducedMotion } from "../../ui/dom";
import { join, leave } from "../motion/beat";

type Piece = Pick<Wire["Piece"], "state" | "loop">;
type Loop = NonNullable<Piece["loop"]>;
/** What a loop needs of a frame, which is an image on the page. */
type Frame = { readonly style: { visibility: string }; readonly isConnected: boolean };

/** The files a piece is drawn with, in the order they show. None: nothing says which. */
export function filesOf({ state, loop }: Piece, still: boolean): string[] {
  if (state === null) return [];
  if (!loop) return [state];
  return still ? [`${state}_still`] : Array.from({ length: loop.frames }, (_, n) => `${state}_${n + 1}`);
}

export function frameAt({ frames, ms }: Loop, now: number): number {
  return Math.floor(now / ms) % frames;
}

/** The loops of one picture. `show` is given anew each time it is drawn, and a loop ends with the picture it was in. `turned`: one has
    another frame. */
export class Loops {
  private turns: ((now: number) => number | null)[] = [];

  still(): boolean {
    return reducedMotion();
  }

  show(running: { loop: Loop; frames: Frame[] }[], turned: () => void = () => undefined): void {
    this.turns.forEach(leave);
    this.turns = running.map(({ loop, frames }) => (now) => {
      const clock = Date.now(), at = frameAt(loop, clock);
      frames.forEach((frame, n) => { frame.style.visibility = n === at ? "" : "hidden"; });
      turned();
      return frames[0]?.isConnected ? now + loop.ms - clock % loop.ms : null;
    });
    this.turns.forEach((turn) => { turn(performance.now()); join(turn); });
  }
}
