// The Stores tab of a wide page (SC46): every place's stores as full rows, with the column's whole height.
import { el, setText } from "../../ui/dom";
import type { Tab } from "../shell/home";
import { storesShown } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { Stores } from "./stores";

export const freshStores = (view: View, ctx: ScreenContext): number => storesShown(view).filter((s) => ctx.fresh.marked(s.store, s.new)).length;

export function storesTab(ctx: ScreenContext): Tab {
  const node = el("div", "stores-page");
  const title = el("h1", "screen-title");
  const stores = new Stores(ctx);
  node.append(title, stores.node);
  return {
    node,
    draw(view) {
      setText(title, ctx.word("tab_stores"));
      const all = storesShown(view);
      stores.draw(view, all);
      ctx.fresh.openAll(all.map((s) => [s.store, s.new]));
    },
    showStore: (id, at) => { stores.show(id, at); },
    left: () => { stores.left(); },
  };
}
