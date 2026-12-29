// What is open in the Book's page: one page, or the journal as a spread of two where the column has the width, which the
// bar's arrows turn. A page is read by being drawn here.
import { el } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import type { BarShows } from "./bar";
import type { Kept } from "./kept";
import { leaf, leafKey, reveal, type Leaf } from "./leaf";
import { sheets, spread, type Turns } from "./sheets";

export interface Over {
  readonly node: HTMLElement;
  /** False: no page is open, or the one that was is gone from the Book. */
  draw(view: View): boolean;
  /** What the bar has for the page that is up. */
  way(): BarShows;
  /** Turns the journal. False: it isn't up, or there is no page that way. */
  turn(by: -1 | 1): boolean;
}

export function over(ctx: ScreenContext, kept: Kept, back: () => void, turned: (by: -1 | 1) => void, resized: () => void, led: () => boolean): Over {
  const node = el("div", "book-open");
  const holder = el("div");
  /** The journal's Back and Next, while it is what is up. */
  let turns: Turns | null = null;
  let way: BarShows = null;
  // as wide as the narrowest column that holds two pages
  const measure = el("div", "spread-measure"), ruler = el("div");
  measure.append(ruler);
  node.append(measure, holder);
  const two = (): boolean => node.clientWidth > 0 && node.clientWidth >= ruler.clientWidth;
  const cuts = sheets(ctx, kept, () => {
    if (!turns || node.clientWidth === 0) return;
    if (two() !== paired || (paired && cuts.moved())) resized();
    // gone from a spread to one page: the words that were open stay in sight
    const cutAt = kept.cutAt, found = kept.page === null ? null : kept.find(kept.page);
    if (!paired && found && cutAt && cutAt !== "end") reveal(node, found.page, cutAt);
  });
  node.append(cuts.node);
  let drawn = "", paired = false, up: Leaf[] = [];
  swipes(node, (by) => { if (turns) turned(by); });
  /** Whether each page on screen was new as it was opened, which it goes on saying while it is up. */
  const fresh = new Map<string, boolean>();
  cuts.watch(node, ruler);
  return {
    node,
    way: () => way,
    turn: (by) => {
      const to = by < 0 ? turns?.back : turns?.next;
      if (!to) return false;
      kept.page = to.page;
      kept.cutAt = to.cutAt;
      return true;
    },
    draw: (view) => {
      const found = kept.page === null ? null : kept.find(kept.page);
      if (!found) {
        kept.page = null;
        turns = null;
        way = null;
        drawn = "";
        fresh.clear();
        return false;
      }
      const { chapter, page } = found, journal = chapter.part === "journal";
      node.hidden = false;   // its width is what says how many pages there are
      paired = journal && two();
      const at = journal ? spread(cuts.of(view, chapter.pages, paired), page, paired) : null;
      const shown = at?.shown ?? [{ page, spans: null, first: true, last: true }];
      if (at && kept.cutAt === "end") {   // from here on it is the words that are open
        kept.page = shown[0]!.page.page;
        kept.cutAt = shown[0]!.spans?.[0] ?? null;
      }
      turns = at;
      reading(kept, fresh, view, shown);
      const key = JSON.stringify([paired, shown.map((s) => [leafKey(view, s.page), s.first, s.spans])]);
      if (key !== drawn) {
        drawn = key;
        up = shown.map((s) => leaf(ctx, view, chapter.part, s.page, fresh.get(s.page.page)!, kept, s.spans && { spans: s.spans, first: s.first }));
        holder.replaceChildren(shown.length === 1 && !paired ? up[0]!.node : open(up.map((l) => l.node)));
      }
      for (const l of up) l.draw?.(view);
      if (at) {
        way = { kind: "turns", at: ctx.word("bar_need", { n: String(at.upto), all: String(at.all) }), back: at.back === null ? null : () => turned(-1), on: at.next === null ? null : () => turned(1) };
      } else {
        // the notes have no list they were opened from, and a page a link led to has the Back under the home screen's page
        way = { kind: "page", to: chapter.title, back: chapter.part === "notes" || led() ? null : back };
      }
      return true;
    },
  };
}

/** A day says it is new while it is up, and is read once its last page is shown. */
function reading(kept: Kept, fresh: Map<string, boolean>, view: View, shown: Turns["shown"]): void {
  for (const id of fresh.keys()) if (!shown.some((s) => s.page.page === id)) fresh.delete(id);
  for (const { page, last } of shown) {
    if (!fresh.has(page.page)) fresh.set(page.page, kept.unread(view).includes(page.page));
    if (last) kept.read(view, page.page);
  }
}

/** Two leaves side by side: after the newest page, the second is bare. */
function open(leaves: readonly HTMLElement[]): HTMLElement {
  const pair = el("div", "book-spread");
  pair.append(...leaves);
  if (leaves.length === 1) {
    const bare = el("div", "book-leaf hand");
    bare.setAttribute("aria-hidden", "true");
    pair.append(bare);
  }
  return pair;
}

/** A finger drawn across: rightward is back, as a leaf is turned. */
function swipes(node: HTMLElement, turn: (by: -1 | 1) => void): void {
  let from: { x: number; y: number } | null = null;
  node.addEventListener("touchstart", (e) => {
    const t = e.touches.length === 1 ? e.touches[0]! : null;
    from = t && { x: t.clientX, y: t.clientY };
  }, { passive: true });
  node.addEventListener("touchend", (e) => {
    const t = e.changedTouches[0];
    if (!from || !t) return;
    const dx = t.clientX - from.x, dy = t.clientY - from.y;
    from = null;
    if (Math.abs(dx) > 60 && Math.abs(dx) > 2 * Math.abs(dy)) turn(dx > 0 ? -1 : 1);
  }, { passive: true });
}
