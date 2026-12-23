// What stands above every screen: the goal, the season and the stores (SC44 to SC46). A scene has the goal alone. To add a
// card, write a Folded and add its row to FOLDED; its tile stands beside the others and its panel opens under them.
import { el } from "../../ui/dom";
import { Layer } from "../../ui/back";
import type { ScreenContext, View } from "../shell/screen";
import { GoalLine } from "./goal";
import { turned } from "./rates";
import { seasonCard } from "./season";
import { storesCard } from "./stores";

export interface Folded {
  readonly panel: HTMLElement;
  /** Puts the panel right, and answers what its tile says. Null: there is nothing to open. */
  draw(view: View): Node[] | null;
  /** The player has the panel open. */
  opened?(view: View): void;
}

const FOLDED: readonly { id: string; make(ctx: ScreenContext): Folded }[] = [{ id: "season", make: seasonCard }, { id: "stores", make: storesCard }];
const TICK_MS = 5000;

export class Head {
  readonly node = el("div", "page-head");
  private readonly goal: GoalLine;
  private readonly tiles = el("div", "head-tiles");
  private readonly cards;
  private readonly layer = new Layer(() => { this.unfold(null); });
  private open: string | null = null;
  private shown: { view: View; whole: boolean } | null = null;
  private asked: View | null = null;

  constructor(private readonly ctx: ScreenContext) {
    this.goal = new GoalLine(ctx);
    this.cards = FOLDED.map(({ id, make }) => {
      const card = make(ctx), tile = el("button", "head-tile");
      tile.type = "button";
      tile.dataset["card"] = id;
      tile.addEventListener("click", () => { this.unfold(this.open === id ? null : id); });
      card.panel.classList.add("head-panel");
      return { id, card, tile };
    });
    this.tiles.append(...this.cards.map((c) => c.tile));
    this.node.append(this.goal.node, this.tiles, ...this.cards.map((c) => c.card.panel));
    if (typeof ResizeObserver !== "undefined") {
      const watch = new ResizeObserver(() => { this.measure(); });
      watch.observe(this.goal.node);
      watch.observe(this.tiles);
    }
    this.unfold(null);
    window.setTimeout(this.tick, TICK_MS);
  }

  draw(view: View, whole: boolean): void {
    this.shown = { view, whole };
    this.goal.draw(view, whole);
    this.tiles.hidden = !whole;
    if (!whole) this.unfold(null);
    this.drawCards(view);
  }

  private drawCards(view: View): void {
    for (const { id, card, tile } of this.cards) {
      const said = card.draw(view);
      tile.hidden = said === null;
      tile.replaceChildren(...(said ?? []));
      if (said === null && this.open === id) this.unfold(null);
    }
  }

  private unfold(id: string | null): void {
    this.open = id;
    this.tiles.classList.toggle("unfolded", id !== null);
    for (const c of this.cards) {
      c.tile.setAttribute("aria-expanded", String(c.id === id));
      c.card.panel.hidden = c.id !== id;
    }
    this.layer.set(id !== null);
    const card = this.cards.find((c) => c.id === id)?.card;
    if (card?.opened && this.shown) { card.opened(this.shown.view); this.drawCards(this.shown.view); }
  }

  /** The amounts move with the clock. Once a store has filled or run out, what the game says of it now is asked for. */
  private readonly tick = (): void => {
    window.setTimeout(this.tick, TICK_MS);
    if (!this.node.isConnected || !this.shown?.whole) return;
    const { view } = this.shown;
    if (this.asked !== view && turned(view, this.ctx.now())) { this.asked = view; void this.ctx.actions.open(); }
    else this.drawCards(view);
  };

  /** The screens under it are as tall as what it leaves (css/head.css). */
  private measure(): void {
    const tall = (node: HTMLElement): number => node.getBoundingClientRect().height, style = document.documentElement.style;
    style.setProperty("--goal-h", `${tall(this.goal.node)}px`);
    style.setProperty("--head-h", `${tall(this.goal.node) + tall(this.tiles)}px`);
  }
}
