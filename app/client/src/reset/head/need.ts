// An opened need (SC83): why, the amount of a store it ends at and when it will be over, the tiles of the jobs that end it, as on Tasks, and the rules that wait on it, the player's
// and under them a town mix's (needrules.ts). A part with nothing in it has no heading.
import { el, only, setText, tapFeedback } from "../../ui/dom";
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
import { NeedRules } from "./needrules";

type Need = View["felt"][number];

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
  private readonly mine: NeedRules;
  private readonly towns: NeedRules;
  private readonly why = part("need-why", this.line, this.said, this.holds, this.over);
  private readonly helps = part("need-helps", this.cards);
  private readonly rule: ReturnType<typeof part>;
  private readonly town: ReturnType<typeof part>;
  private readonly looked: Looked;
  private rows = new Map<string, CardRow>();
  private go: (() => void) | null = null;

  constructor(private readonly ctx: ScreenContext) {
    this.looked = new Looked(ctx);
    this.mine = new NeedRules(ctx);
    this.towns = new NeedRules(ctx);
    this.rule = part("need-rule", ...this.mine.nodes);
    this.town = part("need-rule need-town", ...this.towns.nodes);
    this.line.type = "button";
    opens(this.line);
    this.line.addEventListener("click", () => { tapFeedback(); this.go?.(); });
    this.node.hidden = true;
    this.holds.append(this.held);
  }

  /** `need`: the one that is open. Null: none is. */
  draw(view: View, need: Need | null): void {
    if (!need && this.node.hidden) return;
    this.node.hidden = !need;
    only(this.node, need ? [this.why.node, this.helps.node, this.rule.node, this.town.node] : []);   // empty while it is shut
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
    const day = view.days[0], town = need?.for_mix ?? null, theirs = town ? view.days.find((d) => d.owner === town.owner) : undefined;
    const at = day ? need?.waiting ?? [] : [], filled = need?.new_rule ?? null;
    this.mine.draw(view, day, at, filled);
    this.rule.node.hidden = at.length === 0 && !filled;
    setText(this.rule.title, this.ctx.word("heading/need_rule"));
    this.town.node.hidden = !theirs;
    setText(this.town.title, theirs?.name ?? "");
    this.towns.draw(view, theirs, theirs && town ? town.waiting : [], theirs && town ? town.new_rule : null);
  }
}
