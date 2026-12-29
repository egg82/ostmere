// The Stores tab (SC46): every place's stores as full rows, with the column's whole height.
import { el, setText } from "../../ui/dom";
import type { Tab } from "../shell/home";
import { storesShown } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { Stores } from "./stores";

/** Its rows move with the clock. */
const TICK_MS = 5000;

export const freshStores = (view: View, ctx: ScreenContext): number => storesShown(view).filter((s) => ctx.fresh.marked(s.store, s.new)).length;

export function storesTab(ctx: ScreenContext): Tab {
  const node = el("div", "stores-page");
  const title = el("h1", "screen-title");
  const stores = new Stores(ctx);
  let shown: View | null = null;
  node.append(title, stores.node);
  const tick = (): void => {
    window.setTimeout(tick, TICK_MS);
    if (node.isConnected && shown) stores.draw(shown, storesShown(shown));
  };
  window.setTimeout(tick, TICK_MS);
  return {
    node,
    draw(view) {
      shown = view;
      setText(title, ctx.word("tab_stores"));
      const all = storesShown(view);
      stores.draw(view, all);
      ctx.fresh.openAll(stores.inSight(all).map((s) => [s.store, s.new]));
    },
    showStore: (id, at) => { stores.show(id, at); },
    left: () => { stores.left(); },
  };
}
