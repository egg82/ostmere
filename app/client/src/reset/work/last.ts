// Which of the jobs that ended are still to be read: the newest, and with it any the player hasn't had on screen. The server tells of
// every one again until the player next arrives.
import type { View } from "../shell/screen";

const tells = (e: View["ended"][number]): boolean => e.result !== null || e.lines.length + e.hurts.length > 0;

export class Last {
  private from = 0;
  private upto = 0;
  private seen = false;
  /** The lines of ended jobs that have stood their time (party/ended.ts). */
  readonly cleared = new Set<string>();

  /** The view with only those. `onScreen`: the page they stand on is what the player has before them. */
  of(view: View, onScreen: boolean): View {
    const n = view.ended.length;
    if (n < this.upto) { this.from = this.upto = 0; this.seen = false; }
    if (n > this.upto) {
      if (this.seen && view.ended.slice(this.upto).some(tells)) this.from = this.upto;
      this.upto = n;
      this.seen = false;
    }
    if (onScreen) this.seen = true;
    return { ...view, ended: view.ended.filter((e, i) => i >= this.from || (view.opened === null && e.unheard)) };
  }
}
