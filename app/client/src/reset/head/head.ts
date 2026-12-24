// What stands above every screen: the goal, the needs that are on, the season and the stores (SC44 to SC46). A scene has the goal alone. To add a
// card, write a Folded and add its row to FOLDED; its tile stands beside the others and its panel opens under them.
import { el, setText } from "../../ui/dom";
import { noteScreen } from "../../telemetry";
import { Layer } from "../../ui/back";
import type { ScreenContext, View } from "../shell/screen";
import type { Frame } from "../frame/frame";
import { phone, scrolled, scrollPage, wide } from "../frame/scroll";
import { CampBar } from "./camp";
import { ComingLine } from "./coming";
import { FeltRow } from "./felt";
import { GoalLine } from "./goal";
import { LowLine } from "./low";
import { turned } from "./rates";
import { seasonCard } from "./season";
import { storesCard } from "./stores";

export interface Folded {
  readonly panel: HTMLElement;
  /** Puts the panel right, and answers what its tile says. Null: there is nothing to open. */
  draw(view: View): Node[] | null;
  /** The player has the panel open. */
  opened?(view: View): void;
  /** Brings this one on screen. The panel is open. */
  bring?(id: string): void;
}

const FOLDED: readonly { id: string; make(ctx: ScreenContext): Folded }[] = [{ id: "season", make: seasonCard }, { id: "stores", make: storesCard }];
const TICK_MS = 5000, SECOND_MS = 1000;

export class Head {
  private readonly goal: GoalLine;
  private readonly coming: ComingLine;
  private readonly comingNotes = el("div", "coming-notes");
  private readonly felt = new FeltRow();
  private readonly camp = new CampBar();
  private readonly low: LowLine;
  private readonly tiles = el("div", "head-tiles");
  /** The notes about a store stand under the tiles while the stores are folded away, and in their rows when they aren't. */
  private readonly notes = el("div", "head-notes");
  private readonly cards;
  private readonly layer = new Layer(() => { this.back(); });
  /** Where the player was when a link opened the stores, to go back to. Null: no link did. */
  private from: number | null = null;
  private readonly return = el("button", "head-back");
  /** The screen an open panel stands over, as reported. Null: none is open. */
  private below: string | null = null;
  private open: string | null = null;
  private shown: { view: View; whole: boolean; home: boolean; under: HTMLElement } | null = null;
  private asked: View | null = null;

  constructor(private readonly ctx: ScreenContext, private readonly frame: Frame) {
    this.goal = new GoalLine(ctx);
    this.coming = new ComingLine(ctx);
    this.low = new LowLine(ctx, (id) => { this.toStore(id); });
    this.cards = FOLDED.map(({ id, make }) => {
      const card = make(ctx), tile = el("button", "head-tile");
      tile.type = "button";
      tile.dataset["card"] = id;
      tile.addEventListener("click", () => { this.unfold(this.open === id ? null : id); });
      card.panel.classList.add("head-panel");
      return { id, card, tile };
    });
    this.return.type = "button";
    this.return.addEventListener("click", () => { this.back(); });
    this.tiles.append(...this.cards.map((c) => c.tile), this.return);
    frame.fill(this.goal.node, [this.felt.node, this.camp.node], [this.coming.node, this.comingNotes],
      [this.low.node, this.tiles, ...this.cards.map((c) => c.card.panel), this.notes]);
    if (typeof ResizeObserver !== "undefined") {
      const watch = new ResizeObserver(() => { this.measure(); });
      watch.observe(this.goal.node);
      watch.observe(this.coming.node);
      watch.observe(this.felt.node);
      watch.observe(this.camp.node);
      watch.observe(this.low.node);
      watch.observe(frame.strip.node);
      watch.observe(this.tiles);
    }
    this.unfold(null);
    window.setTimeout(this.tick, TICK_MS);
    window.setTimeout(this.second, SECOND_MS);
  }

  /** `whole` but for a scene, which has the goal alone. `home`: nothing is open over the town. `under`: the screen below. */
  draw(view: View, whole: boolean, home: boolean, under: HTMLElement): void {
    this.shown = { view, whole, home, under };
    this.goal.draw(view, whole);
    this.coming.draw(view, whole);
    this.ctx.notes.put(this.comingNotes, this.coming.node.hidden || view.coming === null ? [] : this.ctx.notes.beside(this.ctx, view, "part", "coming"));
    this.felt.draw(view, whole);
    this.camp.draw(view, whole, this.ctx.now());
    this.low.draw(view, whole && phone());
    this.tiles.hidden = !whole;
    if (!whole) { this.below = null; this.unfold(null); }
    this.drawCards(view);
    this.drawNotes();
  }

  /** Where what scrolls begins on screen: under what stays at the top, in one column. */
  goalBottom(): number {
    if (phone()) return this.frame.pinned(this.goal.node);
    return wide() ? 0 : this.goal.node.getBoundingClientRect().bottom;
  }

  /** Opens the stores at this one. */
  toStore(id: string): void {
    if (this.frame.toStore(id)) return;
    this.from ??= scrolled();
    this.unfold("stores");
    this.cards.find((c) => c.id === "stores")?.card.bring?.(id);
  }

  private back(): void {
    const { from } = this;
    this.unfold(null);
    if (from !== null) scrollPage(from);
  }

  private report(id: string | null): void {
    if (id !== null) { const from = noteScreen(id); this.below ??= from; return; }
    if (this.below !== null) noteScreen(this.below);
    this.below = null;
  }

  /** A note about a store whose row the screen below draws is at the row alone. Asked again when that screen turns to another page. */
  drawNotes(): void {
    const { shown, ctx } = this;
    const here = shown?.home && this.open !== "stores";
    const rows = new Set(Array.from(shown?.under.querySelectorAll<HTMLElement>(".store-notes .note") ?? [], (n) => n.dataset["note"]));
    ctx.notes.put(this.notes, here ? ctx.notes.ofStores(ctx, shown.view).filter((n) => !rows.has(n.dataset["note"])) : []);
    this.notes.hidden = !here;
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
    if (id !== "stores") this.from = null;
    this.return.hidden = this.from === null;
    if (this.shown) setText(this.return, this.ctx.word("back"));
    this.tiles.classList.toggle("unfolded", id !== null);
    for (const c of this.cards) {
      c.tile.setAttribute("aria-expanded", String(c.id === id));
      c.card.panel.hidden = c.id !== id;
    }
    this.layer.set(id !== null);
    this.report(id);
    const card = this.cards.find((c) => c.id === id)?.card;
    if (card?.opened && this.shown) { card.opened(this.shown.view); this.drawCards(this.shown.view); }
    this.drawNotes();
  }

  /** The amounts move with the clock. Once a store has filled or run out, what the game says of it now is asked for. */
  private readonly tick = (): void => {
    window.setTimeout(this.tick, TICK_MS);
    if (!this.goal.node.isConnected || !this.shown?.whole) return;
    const { view } = this.shown;
    if (this.asked !== view && turned(view, this.ctx.now())) { this.asked = view; void this.ctx.actions.open(); }
    else { this.camp.draw(view, true, this.ctx.now()); this.low.draw(view, phone()); this.drawCards(view); }
  };

  private readonly second = (): void => {
    window.setTimeout(this.second, SECOND_MS);
    if (this.goal.node.isConnected && this.shown) this.coming.draw(this.shown.view, this.shown.whole);
  };

  /** The screens under it are as tall as what it leaves (css/head.css). */
  private measure(): void {
    const tall = (node: HTMLElement): number => node.getBoundingClientRect().height, style = document.documentElement.style;
    const strip = phone() ? tall(this.frame.strip.node) : 0, coming = phone() ? 0 : tall(this.coming.node);
    style.setProperty("--goal-h", `${wide() ? 0 : phone() ? strip : tall(this.goal.node)}px`);
    style.setProperty("--head-h", `${tall(this.goal.node) + coming + strip + tall(this.low.node) + tall(this.felt.node) + tall(this.camp.node) + tall(this.tiles)}px`);
  }
}
