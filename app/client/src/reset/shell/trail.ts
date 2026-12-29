// Back from a link that took the player to a card, which is on another page than the one it was tapped on (SC2): the
// phone's Back, and a button under the home screen's page. The newest step goes first.
import { el, setText } from "../../ui/dom";
import { Layer } from "../../ui/back";
import { closes } from "../sound/press";
import type { ScreenContext } from "./screen";

export class Trail {
  private steps: { layer: Layer; back(): void }[] = [];

  get any(): boolean {
    return this.steps.length > 0;
  }

  /** `back` puts the player where they were. */
  push(back: () => void): void {
    const layer = new Layer(() => { this.take(layer); });
    this.steps.push({ layer, back });
    layer.set(true);
  }

  back(): void {
    const last = this.steps.at(-1);
    if (last) this.take(last.layer);
  }

  /** The player went somewhere else by themselves. */
  clear(): void {
    for (const s of this.steps.splice(0).reverse()) s.layer.set(false);
  }

  private take(layer: Layer): void {
    const found = this.steps.find((s) => s.layer === layer);
    this.steps = this.steps.filter((s) => s !== found);
    layer.set(false);
    found?.back();
  }
}

export function trailBar(ctx: ScreenContext): { node: HTMLElement; draw(): void } {
  const node = el("div", "trail-bar");
  const button = el("button", "quiet-button");
  button.type = "button";
  closes(button);
  button.addEventListener("click", () => { ctx.trail.back(); });
  node.append(button);
  return {
    node,
    draw: () => {
      node.hidden = !ctx.trail.any;
      if (!node.hidden) setText(button, ctx.word("back"));
    },
  };
}
