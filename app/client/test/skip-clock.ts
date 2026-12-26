// A test's own clock: a timeout costs no real time. The one due first runs as soon as the loop is free, with everything it
// set going done before the next, and the time is then its time. Nothing else moves the clock, so a run repeats.
export function skipClock(): () => void {
  const real = { setTimeout: globalThis.setTimeout, clearTimeout: globalThis.clearTimeout, now: performance.now, date: Date.now };
  const due = new Map<number, { at: number; run: () => void }>(), began = Date.now();
  let now = real.now.call(performance), made = 0, armed = false;
  const arm = (): void => { if (!armed && due.size > 0) { armed = true; setImmediate(step); } };
  const step = (): void => {
    armed = false;
    let first = 0, at = Infinity;
    for (const [id, t] of due) if (t.at < at) { first = id; at = t.at; }
    const next = due.get(first);
    if (!next) return;
    due.delete(first);
    now = at;
    arm();
    next.run();
  };
  Object.assign(globalThis, {
    setTimeout: (run: (...args: unknown[]) => void, ms = 0, ...args: unknown[]): number => {
      due.set(++made, { at: now + Math.max(1, ms), run: () => run(...args) });
      arm();
      return made;
    },
    clearTimeout: (id: number): void => { due.delete(id); },
  });
  performance.now = () => now;
  Date.now = () => began + Math.floor(now);
  return () => {
    due.clear();
    Object.assign(globalThis, { setTimeout: real.setTimeout, clearTimeout: real.clearTimeout });
    performance.now = real.now;
    Date.now = real.date;
  };
}
