// The stores (SC46): the town's and each outpost's under their own names, and on a tap of a rate, everything that changes it.
import { el, keyed, rekey, setText } from "../../ui/dom";
import { heldAt, listed, itemsHeld } from "../shell/amounts";
import { storesShown } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import type { Folded } from "./head";
import { lasts, pressing, rateWriter, type Store } from "./rates";

/** An outpost has stores of the town's names. */
const keyOf = (s: Store): string => `${s.at_place?.id ?? ""}/${s.store}`;

export function storesCard(ctx: ScreenContext): Folded {
  const panel = el("div", "stores-panel");
  let groups = new Map<string, StoreGroup>();
  return {
    panel,
    draw(view) {
      const stores = storesShown(view);
      if (panel.hidden) for (const g of groups.values()) g.left();
      const places = new Map(stores.map((s) => [s.at_place?.id ?? "", s.at_place?.name ?? view.town]));
      const next = keyed(panel, Array.from(places), ([id]) => id, groups, () => new StoreGroup(ctx));
      groups = next;
      for (const [id, name] of places) groups.get(id)!.draw(name, places.size > 1, stores.filter((s) => (s.at_place?.id ?? "") === id));
      if (stores.length === 0) return null;
      const name = el("span", "tile-name", ctx.word("heading/stores"));
      if (stores.some((s) => ctx.fresh.marked(s.store, s.new))) name.append(" ", el("span", "news", ctx.word("new_entry")));
      return [name, under(ctx, view)];
    },
    opened: (view) => { ctx.fresh.openAll(view.stores.map((s) => [s.store, s.new])); },
    bring: (id) => { panel.querySelector(`[data-store="${id}"]`)?.scrollIntoView({ block: "center" }); },
  };
}

function under(ctx: ScreenContext, view: View): HTMLElement {
  const node = el("span", "tile-under");
  const store = pressing(ctx, view), how = store && lasts(ctx, store);
  if (!store || !how) return node;
  node.classList.add(how.shape);
  node.append(el("span", "tile-may-cut", store.at_place ? `${store.name}, ${store.at_place.name}` : store.name), " ", el("span", "lasts-words", how.text));
  return node;
}

export class StoreGroup {
  readonly node = el("section", "store-group");
  private readonly title = el("h2", "group-title");
  private readonly list = el("ul", "store-list");
  private rows = new Map<string, StoreRow>();
  /** Marked New for as long as the player has them in front of them, so nothing moves while they read. */
  private readonly news = new Set<string>();

  constructor(private readonly ctx: ScreenContext) {
    this.node.append(this.title, this.list);
  }

  left(): void { this.news.clear(); }

  draw(name: string, named: boolean, stores: Store[]): void {
    setText(this.title, name);
    this.title.hidden = !named;
    this.rows = keyed(this.list, stores, keyOf, this.rows, () => new StoreRow(this.ctx));
    for (const s of stores) {
      if (this.ctx.fresh.marked(s.store, s.new)) this.news.add(s.store);
      this.rows.get(keyOf(s))!.draw(s, this.news.has(s.store));
    }
  }
}

class StoreRow {
  readonly node = el("li", "store-row");
  private readonly name = el("span", "store-name");
  private readonly how = el("span", "store-lasts");
  private readonly have = el("span", "store-have");
  private readonly rate = el("button", "store-rate");
  private readonly written = el("span", "rate-words");
  private readonly asks = el("span", "heard-only");
  private readonly why = el("ul", "rate-list");
  private sources = new Map<string, { node: HTMLElement }>();
  private open = false;

  constructor(private readonly ctx: ScreenContext) {
    this.rate.type = "button";
    this.rate.append(this.written, this.asks);
    // the whole row takes the tap; the rate is what the keyboard presses, and its click comes up to here
    this.node.addEventListener("click", (e) => {
      if (this.rate.hidden || this.why.contains(e.target as Node)) return;
      this.open = !this.open;
      this.fold();
    });
    this.node.append(this.name, " ", this.have, " ", this.how, " ", this.rate, this.why);
    this.fold();
  }

  private fold(): void {
    this.rate.setAttribute("aria-expanded", String(this.open));
    this.why.hidden = !this.open;
  }

  draw(store: Store, isNew: boolean): void {
    this.node.dataset["store"] = store.store;
    const { ctx } = this, how = lasts(ctx, store), write = rateWriter(store);
    this.name.replaceChildren(store.name, ...(isNew ? [" ", el("span", "news", ctx.word("new_entry"))] : []));
    const out = store.went_out.length > 0;
    // nothing moving a store that is full or out: that word stands where the rate would
    const stands = !out && store.now?.rate === 0 && (how?.shape === "full" || how?.shape === "empty") ? how : null;
    this.how.className = `store-lasts ${how?.shape ?? ""}`;
    const words = out ? ctx.word("wood_out", { list: listed(store.went_out) }) : stands ? undefined : how?.text;
    this.how.replaceChildren(...(words ? [el("span", "lasts-words", words)] : store.now ? [] : [ctx.word("not_counted")]));
    this.have.hidden = store.now === null;
    this.rate.hidden = store.now === null;
    if (this.rate.hidden) { this.open = false; this.fold(); }
    if (store.now === null) return;
    const n = itemsHeld(heldAt(store.now, ctx.now()));
    setText(this.have, store.cap === null ? n : ctx.word("amount", { n, cap: itemsHeld(store.cap) }));
    this.written.className = `rate-words ${stands?.shape ?? ""}`;
    if (stands) this.written.replaceChildren(el("span", "lasts-words", stands.text));
    else setText(this.written, store.now.rate === 0 ? ctx.word("steady") : ctx.word("per_hour", { n: write(store.now.rate) }));
    setText(this.asks, `. ${ctx.word("heading/rate_of", { store: store.name })}`);
    this.drawWhy(store, write);
  }

  private drawWhy(store: Store, write: (rate: number) => string): void {
    const raid = store.wolves === null ? [] : [el("li", "rate-raid", store.wolves)];
    if (store.sources.length === 0) {
      this.sources.clear();
      this.why.replaceChildren(el("li", "", this.ctx.word("rate_none")), ...raid);
      return;
    }
    this.sources = rekey(store.sources, (s) => s.source ?? "", this.sources, () => ({ node: el("li", "rate-source") }));
    this.why.replaceChildren(...store.sources.map((s) => {
      const { node } = this.sources.get(s.source ?? "")!;
      node.replaceChildren(el("span", "", s.name), " ", el("span", "source-rate", write(s.rate)));
      return node;
    }), ...raid);
  }
}
