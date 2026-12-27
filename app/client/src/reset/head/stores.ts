// The stores (SC46): the town's and each outpost's under their own names, the ones that something changes as rows in the order they were taken
// in, and the still ones under them.
import { el, place, rekey, setText } from "../../ui/dom";
import { phone } from "../frame/scroll";
import { TOWN } from "../places/town";
import type { ScreenContext, View } from "../shell/screen";
import type { Store } from "./rates";
import { keyOf, kept, orderOf, placeOf, savedBy, type Order } from "./storeorder";
import { StoreRow } from "./storerow";

/** More still stores than this in one place fold into one line on a phone. */
const MOST_STILL = 12;

/** Every place's stores that it is handed, each under its name where there is more than one place. */
export class Stores {
  readonly node = el("div", "stores-panel");
  private groups = new Map<string, StoreGroup>();

  constructor(private readonly ctx: ScreenContext) {}

  left(): void { for (const g of this.groups.values()) g.left(); }

  draw(view: View, stores: Store[]): void {
    const places = new Map(stores.map((s) => [placeOf(s), s.at_place?.name ?? view.town]));
    const ids = Array.from(places.keys());
    this.groups = rekey(ids, (id) => id, this.groups, () => new StoreGroup(this.ctx));
    place(this.node, ids.map((id) => this.groups.get(id)!.node));
    for (const [id, name] of places) this.groups.get(id)!.draw(view, name, places.size > 1, stores.filter((s) => placeOf(s) === id));
  }

  /** Of these, the ones that are not inside a shut fold. */
  inSight(stores: Store[]): Store[] {
    const folded = new Set(Array.from(this.node.querySelectorAll<HTMLElement>(".store-still")).filter((l) => l.hidden)
      .flatMap((l) => Array.from(l.querySelectorAll<HTMLElement>(".store-row"), (row) => row.dataset["store"])));
    return stores.filter((s) => !folded.has(s.store));
  }

  /** Opens this store's row and brings it on screen, with the keyboard on it. `at`: the place it is in. */
  show(id: string, at?: string): void {
    for (const place of at === undefined ? [TOWN, ...this.groups.keys()] : [at]) if (this.groups.get(place)?.show(id)) return;
  }

}

class StoreGroup {
  readonly node = el("section", "store-group");
  private readonly title = el("h2", "group-title");
  private readonly list = el("ul", "store-list");
  private readonly still = el("ul", "store-still");
  private readonly more = el("button", "store-more");
  private rows = new Map<string, StoreRow>();
  private stills = new Map<string, StoreRow>();
  /** Taken when the page opens or is come back to, and when the player saves a mix or a rule; never by itself. */
  private order: Order | null = null;
  private saved = "";
  private unfolded = false;
  /** Marked New for as long as the player has them in front of them, so nothing moves while they read. */
  private readonly news = new Set<string>();
  private last: [View, string, boolean, Store[]] | null = null;

  constructor(private readonly ctx: ScreenContext) {
    this.more.type = "button";
    this.more.addEventListener("click", () => {
      this.unfolded = !this.unfolded;
      this.draw(...this.last!);
      if (this.unfolded) ctx.fresh.openAll(this.last![3].map((s) => [s.store, s.new]));
    });
    this.node.append(this.title, this.list, this.more, this.still);
    document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") this.order = null; });
  }

  left(): void {
    this.news.clear();
    this.order = null;
    this.unfolded = false;
  }

  show(id: string): boolean {
    const row = [...this.rows.values(), ...this.stills.values()].find((r) => r.node.dataset["store"] === id);
    if (row && this.still.hidden && this.still.contains(row.node)) this.more.click();   // out of its fold, on a phone
    row?.show();
    return row !== undefined;
  }

  draw(view: View, name: string, named: boolean, stores: Store[]): void {
    this.last = [view, name, named, stores];
    const { ctx } = this, now = ctx.now(), saved = savedBy(view);
    this.order = this.order && saved === this.saved ? kept(this.order, view, stores, now) : orderOf(view, stores, now);
    this.saved = saved;
    setText(this.title, name);
    this.title.hidden = !named;
    for (const s of stores) if (ctx.fresh.marked(s.store, s.new)) this.news.add(s.store);
    const by = new Map(stores.map((s) => [keyOf(s), s]));
    const { rows, still } = this.order;
    this.rows = rekey(rows, (k) => k, this.rows, () => new StoreRow(ctx, true));
    this.stills = rekey(still, (k) => k, this.stills, () => new StoreRow(ctx, false));
    for (const [list, own] of [[this.rows, rows], [this.stills, still]] as const) {
      for (const k of own) list.get(k)!.draw(view, by.get(k)!, this.news.has(by.get(k)!.store));
    }
    place(this.list, rows.map((k) => this.rows.get(k)!.node));
    place(this.still, still.map((k) => this.stills.get(k)!.node));
    this.fold(still.map((k) => by.get(k)!));
  }

  private fold(still: Store[]): void {
    const folds = phone() && still.length > MOST_STILL;
    this.more.hidden = !folds;
    this.still.hidden = still.length === 0 || (folds && !this.unfolded);
    this.more.setAttribute("aria-expanded", String(this.unfolded));
    const marked = still.some((s) => this.news.has(s.store));
    const says = this.ctx.word("stores_more", { n: String(still.length) });
    if (this.more.textContent !== says + (marked ? ` ${this.ctx.word("new_entry")}` : "")) this.more.replaceChildren(says, ...(marked ? [" ", el("span", "news", this.ctx.word("new_entry"))] : []));
  }
}
