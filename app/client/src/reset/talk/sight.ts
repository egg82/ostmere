// What the server says the page still owes, reported once it has been in the player's view (rulings 572a, 577): a line of talk and a
// finished card's words alike. All that is remembered is the server's own answer, so what the next one still owes is reported again.
import type { Wire } from "../../api/reset";
import type { Actions } from "../shell/actions";

export type Owed = Wire["TalkLine"] | Wire["Ended"];

interface Watch {
  readonly actions: Actions;
  /** Those still to be seen. */
  readonly left: Map<Element, readonly Owed[]>;
  io: IntersectionObserver | null;
  readonly seen: () => void;
}

const linesOf = (o: Owed): string[] => ("lines" in o ? o.lines.map((l) => l.line) : [o.line]);

/** The screen but for the bars that lie over what scrolls under them. */
function clear(): string {
  let top = 0, bottom = 0;
  for (const bar of document.querySelectorAll<HTMLElement>(".goal-bar, .tab-bar")) {
    if (getComputedStyle(bar).position === "fixed") bottom += bar.offsetHeight || 0;
    else top += bar.offsetHeight || 0;
  }
  return `-${top}px 0px -${bottom}px 0px`;
}

const STEPS = Array.from({ length: 21 }, (_, i) => i / 20);

/** All of it is in view, or its end is where it is taller than the screen (long words at a large text size). */
export function inView(e: Pick<IntersectionObserverEntry, "isIntersecting" | "intersectionRatio" | "boundingClientRect" | "rootBounds">): boolean {
  if (!e.isIntersecting) return false;
  if (e.intersectionRatio >= 0.99) return true;
  return e.rootBounds !== null && e.boundingClientRect.height > e.rootBounds.height && e.boundingClientRect.bottom <= e.rootBounds.bottom + 1;
}

export class Sight {
  private readonly sent = new WeakSet<Owed>();
  private readonly watches = new Map<string, Watch>();

  constructor() {
    // nothing new comes into view as the tab is turned to, so what is there is looked at again
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "hidden") return;
      for (const w of this.watches.values()) for (const node of w.left.keys()) { w.io?.unobserve(node); w.io?.observe(node); }
    });
  }

  /** Reports what of `owed` the server still owes, once for each answer of its, and again if that didn't arrive. */
  report(actions: Actions, owed: readonly Owed[]): void {
    const news = owed.filter((o) => o.unheard && !this.sent.has(o));
    if (news.length === 0) return;
    for (const o of news) this.sent.add(o);
    actions.look({ talk_ids: news.flatMap(linesOf) }).catch(() => { for (const o of news) this.sent.delete(o); });
  }

  /** Reports each once its node has been in view, after `seen`. `key` names what is drawn: its newest nodes take the place of those before. */
  watch(key: string, actions: Actions, nodes: ReadonlyMap<Element, readonly Owed[]>, seen: () => void = () => undefined): void {
    this.watches.get(key)?.io?.disconnect();
    const watch: Watch = { actions, left: new Map([...nodes].filter(([, all]) => all.some((o) => o.unheard && !this.sent.has(o)))), io: null, seen };
    this.watches.set(key, watch);
    // a screen is drawn before it is put in the page, and the bars are measured in the page
    if (watch.left.size > 0) queueMicrotask(() => { if (this.watches.get(key) === watch) this.start(watch); });
  }

  private start(watch: Watch): void {
    const io = new IntersectionObserver((entries) => {
      if (document.visibilityState === "hidden") return;
      const seen: Owed[] = [];
      for (const e of entries) {
        const owed = watch.left.get(e.target);
        if (!owed || !inView(e)) continue;
        seen.push(...owed);
        watch.left.delete(e.target);
        io.unobserve(e.target);
      }
      if (seen.length > 0) watch.seen();
      this.report(watch.actions, seen);
    }, { threshold: STEPS, rootMargin: clear() });
    watch.io = io;
    for (const node of watch.left.keys()) io.observe(node);
  }
}
