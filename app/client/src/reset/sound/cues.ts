// What the screens tell the sound of the lines they put up (SC62): a placed sound hangs on them. Heard by nobody until
// the page's sound is on.
import type { Sound } from "./pick";

export interface Cues {
  /** Lines are about to be shown, one by one or at once, with the view's sounds: theirs are got ready. */
  open(sounds: readonly Sound[], lines: readonly string[]): void;
  /** These are on screen now. */
  show(lines: readonly string[]): void;
}

const NOBODY: Cues = { open: () => undefined, show: () => undefined };
let heard = NOBODY;

export const cues = (): Cues => heard;
export const hearCues = (who: Cues): void => { heard = who; };
