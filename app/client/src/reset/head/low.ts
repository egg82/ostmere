// The one line for a store under the strip, on a phone and on a wide page (SC78): there only while a store is out with something drawing on it, or will be within the hour. A
// tap on it opens that store. It comes, goes and turns to another store as a card does (SC22): with no finger near it.
import { el } from "../../ui/dom";
import { scrollPageBy, scrolled, wide } from "../frame/scroll";
import { storesShown } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { lasts, type Store } from "./rates";
import { drawnOn, keyOf, placeOf } from "./storeorder";
import { opens } from "../sound/press";

const HOUR = 3600;

/** The store that is out with something drawing on it, or else the one that will be soonest within the hour. */
export function low(ctx: ScreenContext, view: View): Store | null {
  const now = ctx.now(), stores = storesShown(view);
  return stores.find((s) => drawnOn(s, now))
    ?? stores.filter((s) => lasts(ctx, s)?.shape === "falling" && s.empties_at! - now <= HOUR).sort((a, b) => a.empties_at! - b.empties_at!)[0] ?? null;
}

export class LowLine {
  readonly node = el("button", "low-line");
  private up: string | null = null;
  /** Whose store it names. */
  private at = "";
  /** Since when it has waited to come, go or turn. */
  private since: number | null = null;
  private late: number | undefined;

  constructor(private readonly ctx: ScreenContext, open: (store: string, at: string) => void) {
    this.node.type = "button";
    opens(this.node);
    this.node.hidden = true;
    this.node.addEventListener("click", () => { open(this.node.dataset["store"]!, this.at); });
  }

  /** `on`: this page has it. */
  draw(view: View, on: boolean): void {
    const { ctx, node } = this, store = on ? low(ctx, view) : null, key = store && keyOf(store);
    window.clearTimeout(this.late);
    if (key !== this.up && on) {
      this.since ??= ctx.press.now();
      const wait = ctx.press.wait(this.since);
      if (wait > 0) { this.late = window.setTimeout(() => { this.draw(view, on); }, wait); return; }
    }
    this.since = null;
    this.up = key;
    this.put(store);
    if (!store) return;
    const how = lasts(ctx, store)!;
    node.dataset["store"] = store.store;
    this.at = placeOf(store);
    node.className = `low-line ${how.shape}`;
    node.replaceChildren(el("span", "tile-may-cut", store.at_place ? `${store.name}, ${store.at_place.name}` : store.name), " ", el("span", "lasts-words", how.text));
  }

  /** On a page that is scrolled, what is on screen stays where it is. A wide page has the line outside the column that scrolls. */
  private put(store: Store | null): void {
    if (this.node.hidden === (store === null)) return;
    const was = this.node.getBoundingClientRect().height;
    this.node.hidden = store === null;
    if (!wide() && scrolled() > 0) scrollPageBy(this.node.getBoundingClientRect().height - was);
  }
}
