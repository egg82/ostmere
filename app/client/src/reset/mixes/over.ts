// The mix page as a layer of the home screen: it stands where the screen's own parts stood, and back closes it.
import { scrollPage, scrolled } from "../frame/scroll";
import { Layer } from "../../ui/back";
import type { ScreenContext, View } from "../shell/screen";
import type { Drafts } from "./drafts";
import { MixPage } from "./page";

export interface DayOver {
  readonly up: boolean;
  open(owner: string, view: View): void;
  close(): void;
  draw(view: View): void;
  /** The home screen is going. */
  left(): void;
}

/** `redraw` puts the home screen's own parts right once they are back. */
export function dayOver(ctx: ScreenContext, node: HTMLElement, drafts: Drafts, redraw: () => void): DayOver {
  const days = new MixPage(ctx, drafts, () => { close(); });
  const layer = new Layer(() => { close(); });
  let under: Node[] = [];
  let cameFrom = 0;

  function close(): void {
    if (!days.node.isConnected) return;
    layer.set(false);
    ctx.visited.day = null;
    node.replaceChildren(...under);
    redraw();
    scrollPage(cameFrom);
    document.querySelector<HTMLElement>(".game .to-day")?.focus({ preventScroll: true });
  }

  return {
    get up() { return days.node.isConnected; },
    open(owner, view) {
      cameFrom = scrolled();
      under = Array.from(node.children);
      layer.set(true);
      ctx.visited.day = owner;
      days.show(owner);
      node.replaceChildren(days.node);
      scrollPage(0);
      days.draw(view);
    },
    close,
    draw: (view) => { days.draw(view); },
    left: () => { layer.set(false); ctx.visited.day = null; },
  };
}
