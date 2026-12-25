// Whether a finger is down or has only just pressed something, so that nothing comes or goes under it: today's rule
// (docs/design/opening-screen/asks-and-cards.md, "Slots don't move"; ui/cards/cards.ts), as ruling 560 bounds it.
const QUIET_MS = 1500;
/** The longest a card waits, however the page is tapped; past it only a finger that is down holds it. */
const LONGEST_MS = 8000;
/** How soon an overdue card looks again for the finger to be up. */
const DOWN_MS = 50;
/** How long after the finger is up its click may still come: a touch's comes by itself, after the browser has told it from a scroll. */
const CLICK_MS = 50;
/** What can be pressed. A press anywhere else holds nothing back once the finger is up. */
const PRESSABLE = "button, a[href], input, select, textarea, summary, label, [role=\"button\"], [role=\"tab\"]";
/** What Space presses, its click coming as the key comes up. In a field it types. */
const SPACED = "button, summary, input[type=\"checkbox\"], input[type=\"radio\"], [role=\"button\"], [role=\"tab\"]";

export class Press {
  private down = false;
  private onThing = false;
  private last = -Infinity;
  private clicking: number | undefined;
  /** What waits for the press to be over. */
  private readonly after = new Set<() => void>();
  /** How many times the page has been pressed. */
  count = 0;

  /** `clock`: milliseconds that only go on. */
  constructor(private readonly clock: () => number) {
    document.addEventListener("pointerdown", (e) => {
      const hit = (e.target as Element).closest(PRESSABLE) as HTMLButtonElement | null;
      this.onThing = hit !== null && !hit.disabled;
      this.down = !e.button;   // the other buttons open the browser's menu, which may keep their end to itself
      window.clearTimeout(this.clicking);
      this.clicking = undefined;
      this.count++;
      if (this.onThing) this.last = clock();
    }, true);
    for (const type of ["pointerup", "pointercancel"]) document.addEventListener(type, () => { this.up(); if (this.onThing) this.last = clock(); }, true);
    // an end that never came: something of the browser's own took it
    document.addEventListener("pointermove", (e) => { if (this.down && e.buttons === 0) this.up(); }, true);
    let spaced = false;
    const release = (): void => {
      if (!spaced) return;
      spaced = false;
      this.up();
      this.last = clock();
    };
    document.addEventListener("keydown", (e) => {
      const { key, repeat, target } = e as KeyboardEvent;
      const hit = key === " " && !repeat ? (target as Element).closest(SPACED) as HTMLButtonElement | null : null;
      if (!hit || hit.disabled) return;
      spaced = this.down = this.onThing = true;
      window.clearTimeout(this.clicking);
      this.clicking = undefined;
      this.count++;
      this.last = clock();
    }, true);
    document.addEventListener("keyup", (e) => { if ((e as KeyboardEvent).key === " ") release(); }, true);
    document.addEventListener("blur", release, true);   // focus gone, and the click with it
  }

  now(): number { return this.clock(); }

  /** Runs it now, or once the press that is on is over, its click with it: a click goes nowhere when what was pressed has left the
   * page before the finger is up. What is asked for twice in one press runs once. */
  whenOver(run: () => void): void {
    if (this.down || this.clicking !== undefined) this.after.add(run);
    else run();
  }

  private up(): void {
    this.down = false;
    window.clearTimeout(this.clicking);
    if (this.onThing) this.clicking = window.setTimeout(() => { this.over(); }, CLICK_MS);
    else this.over();
  }

  private over(): void {
    this.clicking = undefined;
    const waiting = [...this.after];
    this.after.clear();
    for (const run of waiting) run();
  }

  /** Another page is in front: the press that led here was on nothing of this one. */
  turned(): void { this.last = -Infinity; }

  /** Milliseconds until a card that has waited since `since` may come or go: 0 is now. */
  wait(since: number): number {
    const left = Math.max(0, since + LONGEST_MS - this.clock());
    if (this.down) return left ? Math.min(QUIET_MS, left) : DOWN_MS;
    return Math.min(left, Math.max(0, this.last + QUIET_MS - this.clock()));
  }
}

interface Row { said: string; since: number | null }

/** What rows say stays as it is while a finger could be moved from under, since new words can make one taller. */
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
