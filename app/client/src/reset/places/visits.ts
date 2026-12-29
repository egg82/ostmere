// The pages opened from a name or from the map (SC2): a place's, a road's and the Rim's, each over what the player was on, with a Back to it. What is under one stays as it was.
import { el, setText } from "../../ui/dom";
import { Layer } from "../../ui/back";
import type { Screen, ScreenContext, Where } from "../shell/screen";
import { placePage } from "./page";
import { rimPage } from "./rim";
import { roadPage } from "./road";
import { closes } from "../sound/press";

export type Visited = { readonly page: "place" | "road" | "rim"; readonly id: string };

interface Visit {
  /** Its kind and id, as telemetry has it. */
  readonly key: string;
  readonly to: Visited;
  /** What it was opened over: the home screen, the waiting list, or a question by its id. */
  readonly over: string;
  readonly screen: Screen;
  /** The page itself, without its Back: a trail back to it opens it as it was left. */
  readonly inner: Screen;
  readonly layer: Layer;
}

export class Visits {
  private stack: Visit[] = [];

  constructor(private readonly ctx: ScreenContext, private readonly redraw: () => void) {}

  get any(): boolean {
    return this.stack.length > 0;
  }

  /** What is open, the first opened first. */
  get all(): { to: Visited; over: string; inner: Screen }[] {
    return this.stack.map(({ to, over, inner }) => ({ to, over, inner }));
  }

  /** The page on top of this, if one is. */
  top(over: string | null): Screen | null {
    const last = this.stack.at(-1);
    return last && last.over === over ? last.screen : null;
  }

  open(to: Visited, over: string, inner: Screen = this.inner(to)): void {
    const last = this.stack.at(-1);
    const key = `${to.page}/${to.id}`;
    if (last?.key === key && last.over === over) return;
    if (to.page === "place") this.ctx.visited.place = to.id;   // the map's tab has it a tap away (SC1)
    const layer = new Layer(() => { this.drop(layer); this.redraw(); });
    this.stack.push({ key, to, over, layer, inner, screen: this.page(inner, key, layer) });
    layer.set(true);
    this.redraw();
  }

  /** Lets go of those whose `over` isn't there to go back to. */
  keep(there: (over: string) => boolean): void {
    for (const v of [...this.stack].reverse()) if (!there(v.over)) this.drop(v.layer);
  }

  clear(): void {
    this.keep(() => false);
  }

  private drop(layer: Layer): void {
    const found = this.stack.find((v) => v.layer === layer);
    this.stack = this.stack.filter((v) => v !== found);
    found?.screen.left?.();
    layer.set(false);
  }

  private page(inner: Screen, key: string, layer: Layer): Screen {
    const node = el("main", "visit-page");
    const bar = el("div", "foot-bar");
    const back = el("button", "quiet-button");
    back.type = "button";
    closes(back);
    back.addEventListener("click", () => { this.drop(layer); this.redraw(); });
    bar.append(back);
    node.append(inner.node, bar);
    return {
      node,
      where: () => key,
      ...(inner.place === undefined ? {} : { place: inner.place }),
      draw: (view) => { setText(back, this.ctx.word("back")); inner.draw(view); },
      left: () => inner.left?.(),
    };
  }

  private inner(to: Visited): Screen {
    switch (to.page) {
      case "place": return placePage(this.ctx, to.id);
      case "road": return roadPage(this.ctx, to.id);
      case "rim": return rimPage(this.ctx);
    }
  }
}
