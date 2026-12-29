// One store (SC46). One that something changes is a row, and the whole row is one button; a still one is its name and its numbers, and no button
// until it starts to move, a job gives it, a rule names it (1107) or it has an answer that can still be changed (SC85).
import { el, only, place, setText } from "../../ui/dom";
import { changeableOn, decidedRows, type Decided } from "../questions/changeable";
import { Drains } from "./drains";
import { heldAt, itemsHeld, itemsRate, itemsStored } from "../shell/amounts";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import { rateOf, writeRate, type Store } from "./rates";
import { changes, drawnOn, fullAt, wasteAt } from "./storeorder";
import { hasUnder, Why } from "./storewhy";

const HOUR = 3600;

interface Says { when: string; shape: "empty" | "full" | "falling" | "rising" | ""; rate: string }

/** The line under the name, and the rate. A store that is wasting says that where its rate would stand, and nothing says what the numbers show. */
function saysOf(ctx: ScreenContext, view: View, s: Store): Says {
  const now = ctx.now(), rate = rateOf(s);
  const wasted = wasteAt(view, s, now).reduce((sum, w) => sum + w.wasted, 0);
  if (wasted > 0) return { when: "", shape: "full", rate: ctx.word("wasted_here", { n: itemsRate(wasted * HOUR) }) };
  const written = rate === 0 ? ctx.word("steady") : ctx.word("per_hour", { n: writeRate(rate) });
  if (drawnOn(s, now)) {
    return { when: ctx.word("store_empty"), shape: "empty", rate: rate === 0 ? "" : written };
  }
  if (s.empties_at !== null) return { when: ctx.word("empties", { d: span(s.empties_at - now) }), shape: "falling", rate: written };
  // a full store's numbers say it; a time it was to be full by may still be on it
  if (fullAt(s, now)) return { when: "", shape: "", rate: written };
  if (s.fills_at !== null) return { when: ctx.word("fills", { d: span(s.fills_at - now) }), shape: "rising", rate: written };
  return { when: "", shape: "", rate: written };
}

/** Words behind their mark, or nothing. */
function marked(node: HTMLElement, words: string): void {
  if (node.textContent === words && node.childElementCount === (words ? 1 : 0)) return;
  node.replaceChildren(...(words ? [el("span", "lasts-words", words)] : []));
}

/** "18 / 18", the limit fainter. */
function numbers(ctx: ScreenContext, s: Store, node: HTMLElement): void {
  const n = itemsStored(s, heldAt(s.now!, ctx.now()));
  const whole = s.cap === null ? n : ctx.word("amount", { n, cap: itemsHeld(s.cap) });
  if (node.textContent === whole) return;
  node.replaceChildren(...(whole.startsWith(n) && whole !== n ? [n, el("i", "", whole.slice(n.length))] : [whole]));
}

export class StoreRow {
  readonly node = el("li", "store-row");
  private readonly name = el("span", "store-name");
  private readonly have = el("span", "store-have");
  private readonly how = el("span", "store-lasts");
  private readonly rate = el("span", "store-rate");
  private readonly level = el("span", "store-level");
  private readonly button: HTMLButtonElement;
  private readonly why: Why;
  private readonly drains: Drains;
  private readonly changed = el("div", "store-changes");
  private decided = new Map<string, Decided>();
  private open = false;
  private shown: { view: View; store: Store } | null = null;

  /** `row`: it is one of the rows; otherwise it stands among the still ones. */
  constructor(private readonly ctx: ScreenContext, private readonly row: boolean) {
    this.why = new Why(ctx);
    this.drains = new Drains(ctx);
    this.button = el("button", row ? "store-top" : "store-turn");
    this.button.type = "button";
    this.button.addEventListener("click", () => {
      this.open = !this.open;
      const { view, store } = this.shown!;
      this.fold(view, store);
    });
    this.level.setAttribute("aria-hidden", "true");
  }

  private get turned(): boolean { return !this.row && this.button.parentNode !== null; }

  private fold(view: View, store: Store): void {
    this.button.setAttribute("aria-expanded", String(this.open));
    this.why.node.hidden = !this.open;
    this.changed.hidden = !this.open || this.decided.size === 0;
    if (this.open) this.why.draw(view, store, this.turned);
    else this.why.shut();
  }

  /** Opens it, where there is something to open, on screen and with the keyboard on it. */
  show(): void {
    const { view, store } = this.shown!;
    const top = this.button.parentNode ? this.button : this.node;
    if (top === this.button) {
      this.open = true;
      this.fold(view, store);
    } else this.node.tabIndex = -1;
    this.node.scrollIntoView({ block: "nearest" });
    top.focus({ preventScroll: true });
  }

  draw(view: View, store: Store, isNew: boolean): void {
    this.shown = { view, store };
    const { ctx } = this;
    this.node.dataset["store"] = store.store;
    const moving = changes(view, store, ctx.now());
    this.decided = decidedRows(ctx, changeableOn(view, { store: store.store }), this.decided);
    only(this.changed, Array.from(this.decided.values(), (r) => r.node));
    const pressed = (this.row ? store.now !== null : moving || this.open || hasUnder(ctx, view, store)) || this.decided.size > 0;
    const name = [store.name, ...(isNew ? [" ", el("span", "news", ctx.word("new_entry"))] : [])];
    if (this.name.textContent !== name.map((n) => (typeof n === "string" ? n : n.textContent)).join("")) this.name.replaceChildren(...name);
    if (store.now) numbers(ctx, store, this.have);
    else setText(this.have, ctx.word("not_counted"));
    this.node.classList.toggle("turned", !this.row && pressed);
    if (!pressed) {
      this.open = false;
      place(this.node, [this.name, this.have, ...(store.drains.length > 0 ? [this.drains.node] : [])]);
      this.drains.draw(view, store);
      this.button.remove();
      this.why.node.remove();
      this.why.jobs.remove();
      this.changed.remove();
      return;
    }
    if (this.row && store.now) this.drawRow(view, store);
    else {
      this.button.classList.toggle("up", rateOf(store) > 0);
      this.button.classList.toggle("down", rateOf(store) < 0);
      place(this.button, [this.name, this.have]);
    }
    place(this.node, [this.button, ...(store.drains.length > 0 ? [this.drains.node] : []), this.why.node, this.why.jobs, this.changed]);
    this.drains.draw(view, store);
    this.fold(view, store);
  }

  private drawRow(view: View, store: Store): void {
    const says = saysOf(this.ctx, view, store);
    const full = says.shape === "full";
    this.how.className = `store-lasts ${says.shape}`;
    this.rate.className = full ? "store-rate full" : "store-rate";
    marked(this.how, says.when);
    if (full) marked(this.rate, says.rate);
    else setText(this.rate, says.rate);
    this.level.hidden = store.cap === null;
    if (store.cap !== null) this.level.style.setProperty("--full", `${Math.round(Math.min(1, heldAt(store.now!, this.ctx.now()) / store.cap) * 100)}%`);
    place(this.button, [this.name, this.have, this.how, this.rate, this.level]);
  }
}
