// The mix page as a layer of the home screen: it stands where the screen's own parts stood, and back closes it.
import { scrollPage, scrolled } from "../frame/scroll";
import { Layer } from "../../ui/back";
import type { ScreenContext, View } from "../shell/screen";
import type { Drafts } from "./drafts";
import { MixPage } from "./page";
import { spareDrop } from "./spare";

export interface DayOver {
  readonly up: boolean;
  open(owner: string, view: View, mix?: string, made?: (mix: string) => void, part?: string): void;
  close(): void;
  draw(view: View): void;
  /** For each view, open or not: the drafts are fitted to it, and with no day open a spare mix is dropped. */
  tidy(view: View): void;
  /** The home screen is going. */
  left(): void;
}

const within = (node: Element): Element[] => (node.parentElement ? [node, ...within(node.parentElement)] : [node]);

/** `redraw` puts the home screen's own parts right once they are back. */
export function dayOver(ctx: ScreenContext, node: HTMLElement, drafts: Drafts, redraw: () => void): DayOver {
  const days = new MixPage(ctx, drafts, () => { close(); });
  const layer = new Layer(() => { close(); });
  const dropSpare = spareDrop(ctx, drafts);
  let under: Node[] = [];
  let cameFrom = 0;
  let opener: Element | null = null;

  function close(): void {
    if (!days.node.isConnected) return;
    days.via.drop();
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
    open(owner, view, mix, made, part) {
      cameFrom = scrolled();
      opener = document.activeElement;
      under = Array.from(node.children);
      layer.set(true);
      const left = ctx.visited.day;   // still there while the page isn't up: this is Back to it
      ctx.visited.day = { owner };
      if (left) days.resume(left);
      else days.show(owner, mix, made);
      node.replaceChildren(days.node);
      scrollPage(0);
      days.draw(view);
      const row = part ? days.node.querySelector<HTMLElement>(`[data-part="${part}"] .row-more`) : null;
      if (row) row.focus();
      else days.node.querySelector<HTMLElement>("button")?.focus({ preventScroll: true });
    },
    close,
    draw: (view) => { days.draw(view); },
    tidy: (view) => {
      drafts.fit(view);
      if (!days.node.isConnected && ctx.visited.day === null) dropSpare(view);
    },
    left: () => { days.via.drop(); layer.set(false); ctx.visited.day = null; },
  };
}
