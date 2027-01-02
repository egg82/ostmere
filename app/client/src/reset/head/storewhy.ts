// What a store's row opens to (SC46): everything that changes it, each with its own rate, the rules that name it, what is written of it and "New rule",
// then the tiles of the jobs that give it, as on Tasks.
import { el, keyed, only } from "../../ui/dom";
import { percent, rowSaid } from "../mixes/facts";
import { ruleMarks } from "../mixes/rules/level";
import { canMake } from "../mixes/rules/rulechoices";
import { onStore, rulesOpen } from "../mixes/rules/ruleset";
import { overSaid } from "../mixes/rules/shown";
import { keyOf, listedDays, refOf, shareIn } from "../mixes/shares";
import { fill } from "../places/townsrow";
import { span } from "../shell/clock";
import { type CardRow, rowsOf } from "../work/card";
import type { Card } from "../work/facts";
import { Looked } from "../work/looked";
import { itemsStored } from "../shell/amounts";
import type { ScreenContext, View, Where } from "../shell/screen";
import { rateOf, writeRate, type Store } from "./rates";
import { emptyAt, heldOf, wasteAt } from "./storeorder";
import { opens } from "../sound/press";

/** Whose job it is, the player's own day first. Null: nobody does it. */
function doneBy(view: View, card: string): { share: number; said: string; to: Where } | null {
  // an old mix can keep a share for a job that takes no hands now, one that goes on by itself among them
  for (const day of view.cards.some((c) => c.card === card && c.mixable) ? view.days : []) {
    const share = shareIn(view.mixes, day.running, card);
    // the job's own row, or the row of the mix inside that holds it
    const held = view.mixes.find((m) => m.mix === day.running)?.parts.map(refOf) ?? [];
    const row = held.find((r) => (r.kind === "card" ? r.id === card : shareIn(view.mixes, r.id, card, [day.running!]) > 0));
    if (share > 0) return { share, said: rowSaid(view.mixes, day.running, card) ?? percent(share), to: { page: "day", id: day.owner, mix: day.running!, part: row && keyOf(row) } };
  }
  const day = view.days.find((d) => d.job === card);
  return day ? { share: 0, said: "", to: { page: "day", id: day.owner } } : null;
}

interface Line { key: string; cls: string; says: (Node | string)[]; to: Where | null }

const text = (tag: "span" | "b" | "i" | "small", words: string, cls = ""): HTMLElement => el(tag, cls, words);

function sourceLines(ctx: ScreenContext, view: View, store: Store): Line[] {
  const takes = store.wants.length > 0 ? [...store.sources.filter((s) => s.rate > 0), ...store.wants] : store.sources;
  // a drain stands on its own line under the row (SC82)
  const rest = takes.filter((s) => !store.drains.some((d) => d.source === s.source && s.rate < 0 && (d.source !== null || s.rate === -d.rate)));
  const rows: { source: string | null; name: string; rate: string }[] = rest.map((s) => ({ source: s.source, name: s.name, rate: writeRate(s.rate) }));
  // a job whose whole make is wasted changes nothing, and is listed for its share
  for (const w of wasteAt(view, store, ctx.now())) {
    const card = view.cards.find((c) => c.card === w.card);
    if (card && !rows.some((r) => r.source === w.card)) rows.push({ source: w.card, name: card.name, rate: "" });
  }
  const lines = rows.map((r) => {
    const job = r.source !== null && view.cards.some((c) => c.card === r.source) ? doneBy(view, r.source) : null;
    const name = text("span", r.name);
    if (job && job.share > 0) name.append(" ", text("i", `${job.said}%`));
    return { key: `source ${r.source ?? ""}`, cls: "rate-source", says: [name, " ", text("b", r.rate, "source-rate")], to: job?.to ?? null };
  });
  return lines.sort((a, b) => Number(b.to !== null) - Number(a.to !== null));
}

/** What each entry of Next holds of it, which leads to Next at that entry. */
function heldLines(ctx: ScreenContext, store: Store): Line[] {
  return heldOf(store).map((h) => {
    const n = itemsStored(store, h.units);
    return { key: `held ${h.card}`, cls: "rate-held", says: [text("span", ctx.word("held_for", { n, card: h.name }))], to: { page: "next" as const, id: h.card } };
  });
}

function ruleLines(ctx: ScreenContext, view: View, store: Store): Line[] {
  if (!rulesOpen(view) || store.at_place !== null) return [];
  return view.days.flatMap((day) => day.rules.flatMap((rule, n) => {
    const { when } = rule;
    if (!onStore(when) || when.store !== store.store) return [];
    const who = listedDays(view).length > 1 ? `${day.name}, ` : "";
    const line = text("span", `${who}${n + 1}. ${store.name} ${ruleMarks(ctx, when)}`), over = overSaid(ctx, day, n);
    if (over) line.append(text("small", over));
    return [{ key: `rule ${day.owner} ${n}${over && " over"}`, cls: over ? "rate-rule passed" : "rate-rule", says: [line], to: { page: "rules" as const, id: day.owner, rule: n } }];
  }));
}

/** A store that started to move says first when it is out or full, and its rate. */
function ownLine(ctx: ScreenContext, store: Store): Line {
  const now = ctx.now(), rate = rateOf(store);
  const at = emptyAt(store, now) && rate <= 0 ? null : store.empties_at ?? store.fills_at;
  const when = at === null ? "" : ctx.word(store.empties_at !== null ? "empties" : "fills", { d: span(at - now) });
  return { key: "own", cls: "rate-own", says: [text("span", when), " ", text("b", ctx.word("per_hour", { n: writeRate(rate) }))], to: null };
}

function linesOf(ctx: ScreenContext, view: View, store: Store, turned: boolean): Line[] {
  const lines = [...(turned && rateOf(store) !== 0 ? [ownLine(ctx, store)] : []), ...sourceLines(ctx, view, store), ...heldLines(ctx, store), ...ruleLines(ctx, view, store)];
  if (store.wolves !== null) lines.push({ key: "raid", cls: "rate-raid", says: [store.wolves], to: null });
  if (store.kept !== null) lines.push({ key: "kept", cls: "rate-raid", says: [store.kept], to: null });
  if (rulesOpen(view) && store.at_place === null && canMake(view)) {
    lines.push({ key: "new", cls: "rate-new", says: [ctx.word("new_rule")], to: { page: "rules", id: view.days[0]!.owner, store: store.store } });
  }
  return lines;
}

/** The player's own jobs on the page that give it. */
const givenBy = (view: View, store: Store): Card[] => store.made_by.flatMap((id) => view.cards.find((c) => c.card === id && !c.theirs) ?? []);

/** Whether anything but its rate stands under it: a job that gives it, or a rule that names it (1107). */
export const hasUnder = (ctx: ScreenContext, view: View, store: Store): boolean =>
  givenBy(view, store).length > 0 || ruleLines(ctx, view, store).length > 0;

/** One line of the list. What can be pressed stays the same button through every draw. */
class WhyRow {
  readonly node: HTMLLIElement;
  private readonly body: HTMLElement;
  private to: Where | null = null;

  constructor(ctx: ScreenContext, cls: string, pressed: boolean) {
    this.node = el("li", `${cls}${pressed ? " to" : ""}`);
    if (!pressed) { this.body = this.node; return; }
    const button = el("button", cls === "rate-new" ? "quiet-button" : "rate-go");
    button.type = "button";
    button.addEventListener("click", () => { if (this.to) ctx.goTo(this.to); });
    opens(button);
    this.node.append(button);
    this.body = button;
  }

  draw(line: Line): void {
    this.to = line.to;
    fill(this.body, line.says.map((n) => (typeof n === "string" ? n : `${(n as Element).className} ${n.textContent}`)), () => line.says);
  }
}

export class Why {
  readonly node = el("ul", "rate-list");
  private rows = new Map<string, WhyRow>();
  readonly jobs = el("ul", "card-list store-jobs");
  private readonly looked: Looked;
  private cards = new Map<string, CardRow>();

  constructor(private readonly ctx: ScreenContext) {
    this.looked = new Looked(ctx);
  }

  shut(): void {
    this.jobs.hidden = true;
    if (this.cards.size === 0) return;
    for (const row of this.cards.values()) row.shut();
    this.looked.left();
  }

  draw(view: View, store: Store, turned: boolean): void {
    const lines = linesOf(this.ctx, view, store, turned);
    this.rows = keyed(this.node, lines, (l) => `${l.key} ${l.to ? "to" : ""}`, this.rows, (l) => new WhyRow(this.ctx, l.cls, l.to !== null));
    for (const l of lines) this.rows.get(`${l.key} ${l.to ? "to" : ""}`)!.draw(l);
    this.drawJobs(view, store);
  }

  private drawJobs(view: View, store: Store): void {
    const mine = givenBy(view, store);
    this.cards = rowsOf(this.ctx, this.looked, this.cards, mine, view.opened !== null);
    only(this.jobs, mine.map((c) => this.cards.get(c.card)!.node));
    for (const c of mine) this.cards.get(c.card)!.draw(c, view);
    this.jobs.hidden = mine.length === 0;
  }
}
