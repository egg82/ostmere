// Which of the jobs that ended are still to be read: the newest, and with it any the player hasn't had on screen. The server tells of
// every one again until the player next arrives. After the opening and in it, this is where the server is told of their words.
import type { Actions } from "../shell/actions";
import type { View } from "../shell/screen";

const tells = (e: View["ended"][number]): boolean => e.result !== null || e.lines.length + e.hurts.length > 0;

const keyOf = (e: View["ended"][number]): string => `${e.card} ${e.at}`;

export class Last {
  private readonly reported = new Set<string>();
  private readonly watched = new Map<string, IntersectionObserver>();
  private from = 0;
  private upto = 0;
  private seen = false;

  /** These ends' words have been on screen. Each is told once, and again only if that didn't arrive. */
  report(actions: Actions, ends: View["ended"]): void {
    const owed = ends.filter((e) => !this.reported.has(keyOf(e)));
    if (owed.length === 0) return;
    for (const e of owed) this.reported.add(keyOf(e));
    actions.look({ talk_ids: owed.flatMap((e) => e.lines.map((l) => l.line)) }).catch(() => { for (const e of owed) this.reported.delete(keyOf(e)); });
  }

  /** Reports it once the last of its words is on screen. A card is drawn again and again: only its newest node is watched. */
  watch(actions: Actions, end: View["ended"][number], last: Element): void {
    const key = keyOf(end);
    this.watched.get(key)?.disconnect();
    if (this.reported.has(key)) return;
    const seen = new IntersectionObserver((entries) => {
      if (document.visibilityState === "hidden" || !entries.some((x) => x.isIntersecting)) return;
      seen.disconnect();
      this.report(actions, [end]);
    }, { threshold: 1 });
    seen.observe(last);
    this.watched.set(key, seen);
  }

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
