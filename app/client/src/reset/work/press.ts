// Whether a finger is down or has only just pressed something, so that nothing comes or goes under it: today's rule
// (docs/design/opening-screen/asks-and-cards.md, "Slots don't move"; ui/cards/cards.ts), as ruling 560 bounds it.
const QUIET_MS = 1500;
/** The longest a card waits, however the page is tapped; past it only a finger that is down holds it. */
const LONGEST_MS = 8000;
/** How soon an overdue card looks again for the finger to be up. */
const DOWN_MS = 50;
/** What can be pressed. A press anywhere else holds nothing back once the finger is up. */
const PRESSABLE = "button, a[href], input, select, textarea, summary, label, [role=\"button\"], [role=\"tab\"]";

export class Press {
  private down = false;
  private onThing = false;
  private last = -Infinity;
  /** How many times the page has been pressed. */
  count = 0;

  /** `clock`: milliseconds that only go on. */
  constructor(private readonly clock: () => number) {
    document.addEventListener("pointerdown", (e) => {
      const hit = (e.target as Element).closest(PRESSABLE) as HTMLButtonElement | null;
      this.onThing = hit !== null && !hit.disabled;
      this.down = true;
      this.count++;
      if (this.onThing) this.last = clock();
    }, true);
    for (const type of ["pointerup", "pointercancel"]) document.addEventListener(type, () => { this.down = false; if (this.onThing) this.last = clock(); }, true);
  }

  now(): number { return this.clock(); }

  /** Another page is in front: the press that led here was on nothing of this one. */
  turned(): void { this.last = -Infinity; }

  /** Milliseconds until a card that has waited since `since` may come or go: 0 is now. */
  wait(since: number): number {
    const left = Math.max(0, since + LONGEST_MS - this.clock());
    if (this.down) return left ? Math.min(QUIET_MS, left) : DOWN_MS;
    return Math.min(left, Math.max(0, this.last + QUIET_MS - this.clock()));
  }
}
