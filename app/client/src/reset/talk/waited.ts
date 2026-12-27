// Which notes have waited for room through a whole visit (921, SC53). A visit is this tab's, until it closes or the page has been away
// for an hour, as long as the server's (NEW_VISIT in game/calendar.py): a reload keeps it.
import { browserStore } from "../mixes/drafts";

/** The visit, in this tab's session: when it began and when the page was last in it. */
const VISIT = "ostmere.visit";
/** The visit that each waiting note began to wait in, by its line, in the browser. */
const WAITED = "ostmere.waited";
const AWAY_MS = 3_600_000;

interface Visit { readonly id: number; readonly at: number }

export class Waited {
  private visit = 0;
  private lines: Record<string, number> | null = null;
  /** The visit in which each note last found room. */
  private readonly stood = new Map<string, number>();

  /** The page is in front of the player. */
  here(): void {
    const now = Date.now();
    let was: Visit | null = null;
    try { was = JSON.parse(sessionStorage.getItem(VISIT) ?? "null") as Visit | null; } catch { /* no session: this page is a visit */ }
    this.visit = was && now - was.at < AWAY_MS ? was.id : now;
    try { sessionStorage.setItem(VISIT, JSON.stringify({ id: this.visit, at: now } satisfies Visit)); } catch { /* the same */ }
  }

  /** Whether it waited in a visit that has ended. */
  through(line: string): boolean {
    const began = this.kept()[line];
    return began !== undefined && began !== this.visit;
  }

  /** It has found no room. The visit that it first did so in stays; one that it was up in isn't waited through. */
  waits(line: string): void {
    if (this.kept()[line] === undefined && this.stood.get(line) !== this.visit) this.keep({ ...this.kept(), [line]: this.visit });
  }

  /** It is up. One that has waited a visit stays one, or a reload would take it away again. */
  found(line: string): void {
    if (this.through(line)) return;
    this.stood.set(line, this.visit);
    this.forget(line);
  }

  /** It is done with. */
  forget(line: string): void {
    const { [line]: had, ...rest } = this.kept();
    if (had !== undefined) this.keep(rest);
  }

  private kept(): Record<string, number> {
    if (this.lines) return this.lines;
    try { this.lines = JSON.parse(browserStore()?.getItem(WAITED) ?? "{}") as Record<string, number>; } catch { this.lines = {}; }
    return this.lines;
  }

  private keep(lines: Record<string, number>): void {
    this.lines = lines;
    try { browserStore()?.setItem(WAITED, JSON.stringify(lines)); } catch { /* full or refused: it waits afresh after a reload */ }
  }
}
