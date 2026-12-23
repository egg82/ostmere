// The mix page as a layer of the home screen: it stands where the screen's own parts stood, and back closes it.
import { Layer } from "../../ui/back";
import type { ScreenContext, View } from "../shell/screen";
import { Drafts } from "./drafts";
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
export function dayOver(ctx: ScreenContext, node: HTMLElement, redraw: () => void): DayOver {
  const days = new MixPage(ctx, new Drafts(browserStore()), () => { close(); });
  const layer = new Layer(() => { close(); });
  let under: Node[] = [];
  let cameFrom = 0;

  function close(): void {
    if (!days.node.isConnected) return;
    layer.set(false);
    ctx.visited.day = null;
    node.replaceChildren(...under);
    redraw();
    window.scrollTo(0, cameFrom);
    node.querySelector<HTMLElement>(".to-day")?.focus({ preventScroll: true });
  }

  return {
    get up() { return days.node.isConnected; },
    open(owner, view) {
      cameFrom = window.scrollY;
      under = Array.from(node.children);
      layer.set(true);
      ctx.visited.day = owner;
      days.show(owner);
      node.replaceChildren(days.node);
      window.scrollTo(0, 0);
      days.draw(view);
    },
    close,
    draw: (view) => { days.draw(view); },
    left: () => { layer.set(false); ctx.visited.day = null; },
  };
}

/** Null where the browser refuses to keep anything. */
function browserStore(): Storage | null {
  try {
    return window.localStorage ?? null;
  } catch {
    return null;
  }
}
