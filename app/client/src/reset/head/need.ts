// An opened need (SC83): why, the amount of a store it ends at and when it will be over, the tiles of the jobs that end it, as on Tasks, and the player's rules that wait on it, as the Rules page has
// them at rest. A part with nothing in it has no heading.
import { el, keyed, only, setText, tapFeedback } from "../../ui/dom";
import { restLine, type Rest } from "../mixes/rules/rest";
import { shownOf } from "../mixes/rules/shown";
import { heldAt } from "../shell/amounts";
import { span } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import { leads } from "../talk/leads";
import { CardRow } from "../work/card";
import { shortBy } from "../work/facts";
import { Looked } from "../work/looked";
import { moveRow } from "../work/opened/moved";
import { opens } from "../sound/press";
import { storeOf, taken } from "./moves";

type Need = View["felt"][number];
interface RuleLine { node: HTMLLIElement; rest: Rest }

function part(cls: string, ...body: HTMLElement[]) {
  const node = el("section", cls), title = el("h2", "group-title");
  node.append(title, ...body);
  return { node, title };
}

export class NeedPanel {
  readonly node = el("div", "head-panel need-panel");
  private readonly line = el("button", "rate-go");
  private readonly said = el("p", "need-line");
  private readonly over = el("p", "need-line");
  private readonly holds = el("ul", "price");
  private readonly held = el("li");
  private readonly cards = el("ul", "card-list");
  private readonly rules = el("ol", "rule-list");
  private readonly make = el("button", "quiet-button need-new");
  private readonly why = part("need-why", this.line, this.said, this.holds, this.over);
  private readonly helps = part("need-helps", this.cards);
  private readonly rule = part("need-rule", this.rules, this.make);
  private readonly looked: Looked;
  private rows = new Map<string, CardRow>();
  private lines = new Map<string, RuleLine>();
  private go: (() => void) | null = null;
  private filled: Need["new_rule"] = null;
  private owner = "";

  constructor(private readonly ctx: ScreenContext) {
    this.looked = new Looked(ctx);
    this.line.type = this.make.type = "button";
    opens(this.line, this.make);
    this.line.addEventListener("click", () => { tapFeedback(); this.go?.(); });
    this.make.addEventListener("click", () => {
      tapFeedback();
      if (this.filled) ctx.goTo({ page: "rules", id: this.owner, filled: this.filled });
    });
    this.node.hidden = true;
    this.holds.append(this.held);
  }

  /** `need`: the one that is open. Null: none is. */
  draw(view: View, need: Need | null): void {
    if (!need && this.node.hidden) return;
    this.node.hidden = !need;
    only(this.node, need ? [this.why.node, this.helps.node, this.rule.node] : []);   // empty while it is shut
    if (!need) this.looked.left();
    this.drawWhy(view, need);
    this.drawHelps(view, need);
    this.drawRules(view, need);
  }

  private drawWhy(view: View, need: Need | null): void {
    const brought = need?.brought ?? null;
    this.go = brought?.leads ? leads(this.ctx, view, brought.leads) : null;
    this.why.node.hidden = !brought;
    setText(this.why.title, this.ctx.word("heading/need_why"));
    this.line.hidden = !this.go;
    this.said.hidden = this.go !== null;
    setText(this.go ? this.line : this.said, brought?.text ?? "");
    this.drawHolds(view, need?.ends_holding ?? null);
    const ends = need?.ends_at ?? null;
    this.over.hidden = ends === null;
    setText(this.over, ends === null ? "" : this.ctx.word("need_ends", { t: span(ends - this.ctx.now()) }));
  }

  /** What there is moves with the store's own row, and stays short until the view says that the need has gone. */
  private drawHolds(view: View, sent: Need["ends_holding"]): void {
    this.holds.hidden = !sent;
    if (!sent) return;
    const now = storeOf(view, sent.store)?.now;
    const p = now ? { ...sent, have_units: Math.min(heldAt(now, this.ctx.now()), sent.need_units - 1) } : sent;
    moveRow(this.ctx, view, { key: p.store, id: p.store, name: p.name, says: [taken(this.ctx, view, p)], goes: undefined, there: shortBy(p) > 0 ? 1 - shortBy(p) / p.need_units : null }, this.held);
  }

  private drawHelps(view: View, need: Need | null): void {
    const mine = (need?.helps ?? []).flatMap((id) => view.cards.find((c) => c.card === id) ?? []);
    for (const [id, row] of this.rows) if (!mine.some((c) => c.card === id)) { row.shut(); this.looked.drop(row.top); }
    const next = new Map(mine.map((c) => [c.card, this.rows.get(c.card) ?? new CardRow(this.ctx, this.looked, c.card)]));
    for (const [id, row] of next) if (!this.rows.has(id)) this.looked.follow(row.top);
    this.rows = next;
    this.looked.take(mine, view.opened !== null);
    only(this.cards, mine.map((c) => next.get(c.card)!.node));
    for (const c of mine) next.get(c.card)!.draw(c, view);
    this.helps.node.hidden = mine.length === 0;
    setText(this.helps.title, this.ctx.word("heading/need_helps"));
  }

  private drawRules(view: View, need: Need | null): void {
    const day = view.days[0];
    const at = day ? need?.waiting ?? [] : [];
    this.owner = day?.owner ?? "";
    this.filled = need?.new_rule ?? null;
    this.lines = keyed(this.rules, at, String, this.lines, (n) => this.ruleLine(n));
    for (const n of at) {
      const { node, rest } = this.lines.get(String(n))!;
      const shown = shownOf(this.ctx, { view, day: day! }, { rule: day!.rules[n]!, id: n, n, number: String(n + 1) }, null, () => false);
      node.classList.toggle("on", shown.on);
      node.classList.toggle("passed", shown.passed);
      rest.draw(shown);
    }
    this.rule.node.hidden = at.length === 0 && !this.filled;
    this.make.hidden = !this.filled;
    setText(this.rule.title, this.ctx.word("heading/need_rule"));
    if (this.filled) setText(this.make, this.ctx.word("new_rule"));
  }

  /** A row leads to its rule on Rules, and a mix's name to the mix. */
  private ruleLine(n: number): RuleLine {
    const node = el("li", "rule-row");
    const rest = restLine(this.ctx, {
      toggle: () => { this.ctx.goTo({ page: "rules", id: this.owner, rule: n }); },
      openMix: (mix) => { this.ctx.goTo({ page: "day", id: this.owner, mix }); },
    }, () => now!);
    let now: Parameters<Rest["draw"]>[0] | null = null;
    rest.tap.removeAttribute("aria-expanded");
    node.append(rest.node);
    return { node, rest: { ...rest, draw: (shown) => { now = shown; rest.draw(shown); } } };
  }
}
