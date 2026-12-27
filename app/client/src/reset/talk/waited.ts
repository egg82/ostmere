// Which notes have waited for room through a whole visit (921, SC53). A visit is this tab's, until it closes or the page has been away
// for an hour, as long as the server's (NEW_VISIT in game/calendar.py): a reload keeps it.
import { browserStore } from "../mixes/drafts";

/** The visit, in this tab's session: when it began, when the page was last in it and the notes that found room in it. */
const VISIT = "ostmere.visit";
/** The visit that each waiting note began to wait in, by its line, in the browser. */
const WAITED = "ostmere.waited";
const AWAY_MS = 3_600_000;

interface Visit { readonly id: number; readonly at: number; readonly stood: readonly string[] }

export class Waited {
  private visit: Visit = { id: 0, at: 0, stood: [] };
  private lines: Record<string, number> | null = null;

  /** The page is in front of the player. */
  here(): void {
    const now = Date.now();
    let was: Visit | null = null;
    try { was = JSON.parse(sessionStorage.getItem(VISIT) ?? "null") as Visit | null; } catch { /* no session: this page is a visit */ }
    this.stay(was && now - was.at < AWAY_MS ? { ...was, at: now } : { id: now, at: now, stood: [] });
  }

  /** Whether it waited in a visit that has ended. */
  through(line: string): boolean {
    const began = this.kept()[line];
    return began !== undefined && began !== this.visit.id;
  }

  /** It has found no room. The visit that it first did so in stays; one that it was up in isn't waited through. */
  waits(line: string): void {
    if (this.kept()[line] === undefined && !this.visit.stood.includes(line)) this.keep({ ...this.kept(), [line]: this.visit.id });
  }

  /** It is up. One that has waited a visit stays one, or a reload would take it away again. */
  found(line: string): void {
    if (this.through(line)) return;
    if (!this.visit.stood.includes(line)) this.stay({ ...this.visit, stood: [...this.visit.stood, line] });
    this.forget(line);
  }

  /** It is done with. */
  forget(line: string): void {
    const { [line]: had, ...rest } = this.kept();
    if (had !== undefined) this.keep(rest);
  }

  private stay(visit: Visit): void {
    this.visit = visit;
    try { sessionStorage.setItem(VISIT, JSON.stringify(visit)); } catch { /* no session: this page is a visit */ }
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
