// Whether a finger is down or has only just left the page, so that nothing comes or goes under it: today's rule
// (docs/design/opening-screen/asks-and-cards.md, "Slots don't move"; ui/cards/cards.ts).
const QUIET_MS = 1500;

export class Press {
  private down = false;
  private last = -Infinity;
  /** How many times the page has been pressed. */
  count = 0;

  /** `clock`: milliseconds that only go on. */
  constructor(private readonly clock: () => number) {
    document.addEventListener("pointerdown", () => { this.down = true; this.count++; this.last = clock(); }, true);
    for (const type of ["pointerup", "pointercancel"]) document.addEventListener(type, () => { this.down = false; this.last = clock(); }, true);
  }

  /** Milliseconds until a card may come or go: 0 is now. */
  wait(): number {
    return this.down ? QUIET_MS : Math.max(0, this.last + QUIET_MS - this.clock());
  }
}
