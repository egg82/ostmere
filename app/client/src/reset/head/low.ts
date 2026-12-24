// A phone's one line for a store (SC78): there only while a store is out with something drawing on it, or will be within the hour. A
// tap on it opens that store. It comes, goes and turns to another store as a card does (SC22): with no finger near it.
import { el } from "../../ui/dom";
import { scrollPageBy, scrolled } from "../frame/scroll";
import type { ScreenContext, View } from "../shell/screen";
import { lasts, pressing, type Store } from "./rates";

const HOUR = 3600;
const keyOf = (s: Store | null): string | null => s && `${s.at_place?.id ?? ""}/${s.store}`;

/** The store that is out or will be within the hour. */
export function low(ctx: ScreenContext, view: View): Store | null {
  const store = pressing(ctx, view), shape = store && lasts(ctx, store)?.shape;
  return shape === "empty" || (shape === "falling" && store!.empties_at! - ctx.now() <= HOUR) ? store : null;
}

export class LowLine {
  readonly node = el("button", "low-line");
  private up: string | null = null;
  /** Since when it has waited to come, go or turn. */
  private since: number | null = null;
  private late: number | undefined;

  constructor(private readonly ctx: ScreenContext, open: (store: string) => void) {
    this.node.type = "button";
    this.node.hidden = true;
    this.node.addEventListener("click", () => { open(this.node.dataset["store"]!); });
  }

  /** `on`: this page has it. */
  draw(view: View, on: boolean): void {
    const { ctx, node } = this, store = on ? low(ctx, view) : null, key = keyOf(store);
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
    node.className = `low-line ${how.shape}`;
    node.replaceChildren(el("span", "tile-may-cut", store.at_place ? `${store.name}, ${store.at_place.name}` : store.name), " ", el("span", "lasts-words", how.text));
  }

  /** On a page that is scrolled, what is on screen stays where it is. */
  private put(store: Store | null): void {
    if (this.node.hidden === (store === null)) return;
    const was = this.node.getBoundingClientRect().height;
    this.node.hidden = store === null;
    if (scrolled() > 0) scrollPageBy(this.node.getBoundingClientRect().height - was);
  }
}
