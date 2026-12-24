// What a row says stays as it is while a finger could be moved from under (press.ts), since new words can make it taller.
import type { Press } from "./press";

interface Row { said: string; since: number | null }

export class Still {
  private rows = new Map<string, Row>();
  private timer: number | undefined;

  /** `again` draws the rows once more. */
  constructor(private readonly press: Press, private readonly again: () => void) {}

  /** `now` has every row that is drawn and what it would say; the answer is what each says. One that wasn't drawn last time says what is so. */
  say(now: ReadonlyMap<string, string>): ReadonlyMap<string, string> {
    window.clearTimeout(this.timer);
    const rows = new Map<string, Row>();
    let soonest = Infinity;
    for (const [key, text] of now) {
      const was = this.rows.get(key);
      const since = was && was.said !== text ? was.since ?? this.press.now() : null;
      const wait = since === null ? 0 : this.press.wait(since);
      if (wait > 0) soonest = Math.min(soonest, wait);
      rows.set(key, was && wait > 0 ? { said: was.said, since } : { said: text, since: null });
    }
    this.rows = rows;
    if (soonest < Infinity) this.timer = window.setTimeout(this.again, soonest);
    return new Map([...rows].map(([key, row]) => [key, row.said]));
  }
}
