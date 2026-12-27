// What stands above every screen: the goal, the needs that are on, the season and the stores (SC44 to SC46). A scene has the goal alone. To add a
// card, write a Folded and add its row to FOLDED; its tile stands beside the others and its panel opens under them.
import { el, setText } from "../../ui/dom";
import { noteScreen } from "../../telemetry";
import { Layer } from "../../ui/back";
import type { ScreenContext, View, Where } from "../shell/screen";
import type { Frame } from "../frame/frame";
import { phone, scrolled, scrollPage, wide } from "../frame/scroll";
import { CampBar } from "./camp";
import { ComingLine } from "./coming";
import { FeltRow } from "./felt";
import { GoalLine } from "./goal";
import { LowLine } from "./low";
import { NeedPanel } from "./need";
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
/** What `open` names where it is a need. */
const NEED = "need:";
/** Whether this page has the line for a store (SC78). */
const lined = (): boolean => phone() || wide();
const TICK_MS = 5000, SECOND_MS = 1000;

export class Head {
  private readonly goal: GoalLine;
  private readonly coming: ComingLine;
  private readonly felt: FeltRow;
  private readonly need: NeedPanel;
  private readonly camp = new CampBar();
  private readonly low: LowLine;
  private readonly tiles = el("div", "head-tiles");
  private readonly cards;
  private readonly layer = new Layer(() => { this.back(); });
  /** Where the player was when a link opened the stores, to go back to. Null: no link did. */
  private from: number | null = null;
  /** The need that was open then, which Back opens again. */
  private was: string | null = null;
  private readonly return = el("button", "head-back");
  /** The screen an open panel stands over, as reported. Null: none is open. */
  private below: string | null = null;
  private open: string | null = null;
  private shown: { view: View; whole: boolean; home: boolean; under: HTMLElement } | null = null;
  private asked: View | null = null;

  constructor(private readonly ctx: ScreenContext, private readonly frame: Frame) {
    this.goal = new GoalLine(ctx);
    this.felt = new FeltRow((need) => { this.unfold(this.open === NEED + need ? null : NEED + need); });
    this.need = new NeedPanel(ctx);
    this.coming = new ComingLine(ctx);
    this.low = new LowLine(ctx, (id, at) => { if (wide()) ctx.goTo({ page: "store", id, at }); else this.toStore(id); });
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
    frame.fill(this.goal.node, [this.felt.node, this.need.node, this.camp.node], this.coming.node, this.low.node, [this.tiles, ...this.cards.map((c) => c.card.panel)]);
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
    this.camp.draw(view, whole, this.ctx.now());
    this.low.draw(view, whole && lined());
    this.tiles.hidden = !whole;
    if (!whole) { this.below = null; this.unfold(null); }
    else if (this.openNeed() && !view.felt.some((f) => f.need === this.openNeed())) this.unfold(null);
    this.drawNeed();
    this.drawCards(view);
  }

  /** Where what scrolls begins on screen: under what stays at the top, in one column. */
  goalBottom(): number {
    if (phone()) return this.frame.pinned(this.goal.node);
    return wide() ? 0 : this.goal.node.getBoundingClientRect().bottom;
  }

  /** For a press that leads to another page: in one column what is open here would stand over it, so it is shut, and what puts it back
   *  is answered. A store opens under the head itself (toStore). */
  shut(page: Where["page"]): () => void {
    const { open, from, was } = this;
    if (open === null || wide() || page === "store") return () => undefined;
    this.unfold(null);
    return () => { this.from = from; this.was = was; this.unfold(open); };
  }

  /** Opens the stores at this one. */
  toStore(id: string): void {
    if (this.frame.toStore(id)) return;
    this.from ??= scrolled();
    if (this.openNeed()) this.was = this.open;
    this.unfold("stores");
    this.cards.find((c) => c.id === "stores")?.card.bring?.(id);
  }

  private back(): void {
    const { from, was } = this;
    this.unfold(was);
    if (from !== null) scrollPage(from);
  }

  private openNeed(): string | null {
    return this.open?.startsWith(NEED) ? this.open.slice(NEED.length) : null;
  }

  private drawNeed(): void {
    if (!this.shown) return;
    const { view, whole } = this.shown, id = this.openNeed();
    this.felt.draw(view, whole, id);
    this.need.draw(view, view.felt.find((f) => f.need === id) ?? null);
  }

  private report(id: string | null): void {
    if (id !== null) { const from = noteScreen(id); this.below ??= from; return; }
    if (this.below !== null) noteScreen(this.below);
    this.below = null;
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
    if (id !== "stores") this.from = this.was = null;
    this.return.hidden = this.from === null;
    if (this.shown) setText(this.return, this.ctx.word("back"));
    this.tiles.classList.toggle("unfolded", id !== null);
    for (const c of this.cards) {
      c.tile.setAttribute("aria-expanded", String(c.id === id));
      c.card.panel.hidden = c.id !== id;
    }
    this.layer.set(id !== null);
    this.report(this.openNeed() ? "need" : id);
    this.drawNeed();
    const card = this.cards.find((c) => c.id === id)?.card;
    if (card?.opened && this.shown) { card.opened(this.shown.view); this.drawCards(this.shown.view); }
  }

  /** The amounts move with the clock. Once a store has filled or run out, what the game says of it now is asked for. */
  private readonly tick = (): void => {
    window.setTimeout(this.tick, TICK_MS);
    this.ctx.press.whenOver(this.beat);
  };

  private readonly beat = (): void => {
    if (document.visibilityState === "hidden" || !this.goal.node.isConnected || !this.shown?.whole) return;   // an open is a visit (SC79), and keep.ts asks once the page is back in sight
    const { view } = this.shown;
    if (this.asked !== view && turned(view, this.ctx.now())) { this.asked = view; void this.ctx.actions.open(); }
    else { this.camp.draw(view, true, this.ctx.now()); this.low.draw(view, lined()); this.drawCards(view); this.drawNeed(); }
  };

  private readonly second = (): void => {
    window.setTimeout(this.second, SECOND_MS);
    if (this.goal.node.isConnected && this.shown) this.coming.draw(this.shown.view, this.shown.whole);
  };

  /** The screens under it are as tall as what it leaves (css/head.css). */
  private measure(): void {
    const tall = (node: HTMLElement): number => node.getBoundingClientRect().height, style = document.documentElement.style;
    const beside = wide() ? 0 : tall(this.goal.node) + tall(this.felt.node) + tall(this.camp.node) + tall(this.low.node);   // over the picture on a wide page
    const strip = phone() ? tall(this.frame.strip.node) : 0, coming = phone() ? 0 : tall(this.coming.node);
    style.setProperty("--goal-h", `${wide() ? 0 : phone() ? strip : tall(this.goal.node)}px`);
    style.setProperty("--head-h", `${beside + coming + strip + tall(this.tiles)}px`);
  }
}
