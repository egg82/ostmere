// The mix page as a layer of the home screen: it stands where the screen's own parts stood, and back closes it.
import { scrollPage, scrolled } from "../frame/scroll";
import { Layer } from "../../ui/back";
import type { ScreenContext, View } from "../shell/screen";
import type { Drafts } from "./drafts";
import { MixPage } from "./page";

export interface DayOver {
  readonly up: boolean;
  open(owner: string, view: View, mix?: string, made?: (mix: string) => void, card?: string): void;
  close(): void;
  draw(view: View): void;
  /** The home screen is going. */
  left(): void;
}

const within = (node: Element): Element[] => (node.parentElement ? [node, ...within(node.parentElement)] : [node]);

/** `redraw` puts the home screen's own parts right once they are back. */
export function dayOver(ctx: ScreenContext, node: HTMLElement, drafts: Drafts, redraw: () => void): DayOver {
  const days = new MixPage(ctx, drafts, () => { close(); });
  const layer = new Layer(() => { close(); });
  let under: Node[] = [];
  let cameFrom = 0;
  let opener: Element | null = null;

  function close(): void {
    if (!days.node.isConnected) return;
    layer.set(false);
    ctx.visited.day = null;
    node.replaceChildren(...under);
    redraw();
    scrollPage(cameFrom);
    // what opened it may be shut in its list by now, or gone from the head: a button on screen stands for it
    const shown = (b: Element): boolean => b.isConnected && within(b).every((n) => !(n as HTMLElement).hidden);
    const at = opener && shown(opener) ? opener as HTMLElement : Array.from(document.querySelectorAll<HTMLElement>(".to-day, .th-mix")).find(shown);
    at?.focus({ preventScroll: true });
  }

  return {
    get up() { return days.node.isConnected; },
    open(owner, view, mix, made, card) {
      cameFrom = scrolled();
      opener = document.activeElement;
      under = Array.from(node.children);
      layer.set(true);
      ctx.visited.day = owner;
      days.show(owner, mix, made);
      node.replaceChildren(days.node);
      scrollPage(0);
      days.draw(view);
      const job = card ? days.node.querySelector<HTMLElement>(`[data-part="card:${card}"] .row-more`) : null;
      if (job) job.focus();
      else days.node.querySelector<HTMLElement>("button")?.focus({ preventScroll: true });
    },
    close,
    draw: (view) => { days.draw(view); },
    left: () => { layer.set(false); ctx.visited.day = null; },
  };
}
