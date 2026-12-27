// What takes from a store all the time, one line each under its row (SC82), in the order it is fed. A line is moved by its ≡ (ui/handle),
// and a press opens it.
import { el, keyed, place, setText } from "../../ui/dom";
import { moveRows, type Moves } from "../../ui/handle/rows";
import type { ScreenContext, View } from "../shell/screen";
import { wishes } from "../shell/turn/wishes";
import { Doing } from "../work/doing";
import { writeRate, type Store } from "./rates";
import { canMake } from "../mixes/rules/rulechoices";
import { rulesOpen } from "../mixes/rules/ruleset";

/** Its pile lasts less than this much more. */
const LOW_S = 6 * 3600;

type Drain = Store["drains"][number];
type State = "fed" | "low" | "out";

/** The order with `key` in the place of `to`; null where that changes nothing. */
function moved(order: readonly string[], key: string, to: string): string[] | null {
  const from = order.indexOf(key), at = order.indexOf(to);
  if (from < 0 || at < 0 || from === at) return null;
  const out = [...order];
  out.splice(at, 0, ...out.splice(from, 1));
  return out;
}

class Line {
  readonly node = el("li", "drain");
  private readonly button = el("button", "drain-line");
  private readonly mark = el("span", "drain-mark");
  private readonly name = el("span", "drain-name");
  private readonly how = el("span", "drain-how");
  private readonly rate = el("span", "drain-rate");
  private readonly more = el("div", "drain-more");
  private readonly costs = el("p", "drain-costs");
  private readonly rule = el("button", "quiet-button");
  private readonly grip;
  private open = false;

  constructor(ctx: ScreenContext, moves: Moves, private readonly store: () => Store) {
    this.grip = moves.grip(this.node);
    this.button.type = this.rule.type = "button";
    this.mark.setAttribute("aria-hidden", "true");
    this.button.append(this.mark, this.name, this.how, this.rate);
    this.button.addEventListener("click", () => { this.open = !this.open; this.fold(); });
    this.rule.addEventListener("click", () => { ctx.goTo({ page: "rules", id: ctx.actions.view!.days[0]!.owner, store: this.store().store }); });
    this.node.append(this.grip.cell, this.button, this.more, this.grip.menu);
    this.fold();
  }

  private fold(): void {
    this.button.setAttribute("aria-expanded", String(this.open));
    this.more.hidden = !this.open;
  }

  draw(ctx: ScreenContext, view: View, d: Drain): void {
    const store = this.store();
    const low = store.empties_at !== null && store.empties_at - ctx.now() < LOW_S;
    const state: State = d.gets_none ? "out" : low ? "low" : "fed";
    this.node.dataset["state"] = state;
    setText(this.name, d.name ?? ctx.word("drain_eating"));
    setText(this.how, ctx.word(`drain_${state}`));
    setText(this.rate, ctx.word("per_hour", { n: writeRate(-d.rate) }));
    setText(this.costs, d.out_costs ?? "");
    setText(this.rule, ctx.word("new_rule"));
    const ruled = rulesOpen(view) && store.at_place === null && canMake(view);
    place(this.more, [...(d.out_costs ? [this.costs] : []), ...(ruled ? [this.rule] : [])]);
    this.grip.draw(d.movable ? d.id : null);
  }
}

export class Drains {
  readonly node = el("ul", "drains");
  private lines = new Map<string, Line>();
  private readonly moves: Moves;
  private shown: { view: View; store: Store } | null = null;

  constructor(private readonly ctx: ScreenContext) {
    const doing = new Doing(ctx, () => { this.node.setAttribute("aria-busy", String(doing.busy)); });
    const wish = wishes(ctx.actions, doing);
    const send = (next: (order: readonly string[]) => string[] | null): void => {
      const store = this.shown!.store.store;
      wish((view) => {
        const order = next(view.stores.find((s) => s.store === store)?.drains.map((d) => d.id) ?? []);
        return order && { kind: "feed_store", store, order };
      });
    };
    this.moves = moveRows({
      root: this.node,
      labels: () => ({ handle: ctx.word("row_handle"), up: ctx.word("rule_up"), down: ctx.word("rule_down") }),
      move: (key, to) => { send((order) => moved(order, key, to)); },
      step: (key, way) => { send((order) => moved(order, key, order[order.indexOf(key) + way] ?? key)); },
      later: (run) => { ctx.press.whenOver(run); },
    });
  }

  draw(view: View, store: Store): void {
    this.shown = { view, store };
    this.node.hidden = store.drains.length === 0;
    if (this.moves.holds(() => { this.draw(this.shown!.view, this.shown!.store); })) return;
    // a line that changes places is put in again, and that drops the keyboard from its handle
    const held = this.node.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
    this.lines = keyed(this.node, store.drains, (d) => d.id, this.lines, () => new Line(this.ctx, this.moves, () => this.shown!.store));
    for (const d of store.drains) this.lines.get(d.id)!.draw(this.ctx, view, d);
    this.moves.drawn();
    if (held?.isConnected && document.activeElement !== held) held.focus({ preventScroll: true });
  }
}
