// "Take out" answers one press at a time (791), wherever it is: the rows move up under the finger, and a second press would take out
// another job.
import type { Press } from "../work/press";

const APART_MS = 1500;
/** When the page's last Take out was done, by its own clock. */
const done = new WeakMap<Press, number>();

/** False: it comes too soon after the last one, and does nothing. */
export function takesOut(press: Press): boolean {
  const at = press.now(), last = done.get(press);
  if (last !== undefined && at - last < APART_MS) return false;
  done.set(press, at);
  return true;
}
