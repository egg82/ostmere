// The place pages opened from a name (SC2), each over what the player was on, with a Back to it. What is under one stays as it was.
import { el, setText } from "../../ui/dom";
import { Layer } from "../../ui/back";
import type { Screen, ScreenContext } from "../shell/screen";
import { placePage } from "./page";

interface Visit {
  readonly id: string;
  /** What it was opened over: the home screen, the waiting list, or a question by its id. */
  readonly over: string;
  readonly screen: Screen;
  readonly layer: Layer;
}

export class Visits {
  private stack: Visit[] = [];

  constructor(private readonly ctx: ScreenContext, private readonly redraw: () => void) {}

  get any(): boolean {
    return this.stack.length > 0;
  }

  /** The page on top of this, if one is. */
  top(over: string | null): Screen | null {
    const last = this.stack.at(-1);
    return last && last.over === over ? last.screen : null;
  }

  open(id: string, over: string): void {
    const last = this.stack.at(-1);
    if (last?.id === id && last.over === over) return;
    this.ctx.visited.place = id;   // the map's tab has it a tap away (SC1)
    const layer = new Layer(() => { this.drop(layer); this.redraw(); });
    this.stack.push({ id, over, layer, screen: this.page(id, layer) });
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

  private page(id: string, layer: Layer): Screen {
    const node = el("main", "visit-page");
    const inner = placePage(this.ctx, id);
    const bar = el("div", "foot-bar");
    const back = el("button", "quiet-button");
    back.type = "button";
    back.addEventListener("click", () => { this.drop(layer); this.redraw(); });
    bar.append(back);
    node.append(inner.node, bar);
    return {
      node,
      where: () => `place/${id}`,
      draw: (view) => { setText(back, this.ctx.word("back")); inner.draw(view); },
      left: () => inner.left?.(),
    };
  }
}
