// A gain's straight ramps, with where the last one has got to worked out here: a param's `value` does not follow its
// automation in every browser, and a ramp turned round halfway has to go on from the level it has.
import type { ParamLike } from "./player";

export function ramper(start: number): (gain: ParamLike, to: number, now: number, seconds: number) => void {
  let from = start, to = start, began = 0, ends = 0;
  return (gain, next, now, seconds) => {
    const level = now >= ends ? to : from + (to - from) * (now - began) / (ends - began);
    gain.cancelScheduledValues(now);
    gain.setValueAtTime(level, now);
    gain.linearRampToValueAtTime(next, now + seconds);
    [from, to, began, ends] = [level, next, now, now + seconds];
  };
}
