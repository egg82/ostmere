// The one clock of what moves by itself. Each frame the browser composes costs as much whether much of the page moved or little, so
// everything moves together, BEAT_HZ times a second at most, and only when something has a new picture. Nothing in a hidden tab.

/** Often enough that a slow thing never shows its steps. A fire's light varies at the same rate (scene/flicker.ts). */
export const BEAT_HZ = 15;
const MS = 1000 / BEAT_HZ;

/** Moves something on to `now`, and says when it next has something new: 0 at each beat, null once it is over. */
export type Turn = (now: number) => number | null;

const due = new Map<Turn, number>();
let timer: number | undefined;
let watching = false;

const hidden = (): boolean => typeof document !== "undefined" && document.visibilityState === "hidden";

function wait(): void {
  window.clearTimeout(timer);
  const next = Math.min(...due.values());
  if (next === Infinity || hidden()) return;
  const now = performance.now();
  timer = window.setTimeout(beat, Math.ceil(Math.max(next, now + 1) / MS) * MS - now);
}

function beat(): void {
  const now = performance.now();
  for (const [turn, from] of due) {
    if (from > now + 1) continue;   // a timer may come a little early
    const next = turn(now);
    if (next === null) due.delete(turn);
    else due.set(turn, next);
  }
  wait();
}

/** `turn` at the next beat, and then as it says. */
export function join(turn: Turn): void {
  if (!watching && typeof document !== "undefined") {
    watching = true;
    document.addEventListener("visibilitychange", () => {
      if (hidden()) window.clearTimeout(timer);
      else { for (const each of due.keys()) due.set(each, 0); beat(); }
    });
  }
  due.set(turn, 0);
  wait();
}

export function leave(turn: Turn): void {
  due.delete(turn);
  wait();
}
