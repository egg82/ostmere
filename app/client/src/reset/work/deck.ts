// The cards of the work page, group by group. Each stands where it stood as the page was opened (slots.ts), comes or goes only
// with no finger near (shell/press.ts), and the screen holds still as one does (SC22).
import { scrollPageBy, scrolled } from "../frame/scroll";
import { lasting } from "../shell/clock";
import { el, only, rekey, setText } from "../../ui/dom";
import { GoneLines } from "../party/ended";
import type { ScreenContext, View } from "../shell/screen";
import { CardRow } from "./card";
import { everyDay, folding } from "./every/day";
import { begun, going, hasHands, type Card } from "./facts";
import type { Looked } from "./looked";
import { Slots } from "./slots";

type Group = "goal" | "changed" | "projects" | "every_day";
/** The goal's own card stands ahead of the three groups, under no heading (SC24). */
const GROUPS: readonly { group: Group; word: "heading/new" | "heading/projects" | "heading/every_day" | null }[] = [
  { group: "goal", word: null }, { group: "changed", word: "heading/new" }, { group: "projects", word: "heading/projects" }, { group: "every_day", word: "heading/every_day" },
];
/** Fewer cards than this have no headings (SC22). */
const HEADED_FROM = 4;
/** While the player is out: where they are and when they are home, and the job they are on first (SC86). */
function outSection() {
  const box = el("section", "work-out"), said = el("p", "away-home"), list = el("ul", "card-list");
  box.hidden = true;
  box.append(said, list);
  return { box, said, list };
}

function drawOut(ctx: ScreenContext, to: ReturnType<typeof outSection>, view: View, row: HTMLElement | null): void {
  const card = view.cards.find((c) => c.card === view.away_on), home = card?.back_at ?? card?.ready_at ?? null;
  to.box.hidden = card === undefined;
  to.said.hidden = home === null;
  if (card && home !== null) setText(to.said, ctx.word("away_home", { where: card.name, t: lasting(home - ctx.now()) }));
  only(to.list, row ? [row] : []);
}

function section({ group, word }: (typeof GROUPS)[number]) {
  const box = el("section", word ? `work-group ${group}` : "work-goal");
  const title = el("h2", "group-title");
  const list = el("ul", "card-list");
  box.append(title, list);
  return { group, word, box, title, list };
}

export class Deck {
  private readonly groups = GROUPS.map(section);
  private readonly out = outSection();
  private readonly slots = new Slots(GROUPS.map((g) => g.group), ["every_day"]);
  private rows = new Map<string, CardRow>();
  private late: number | undefined;
  private readonly lines: GoneLines;
  /** The jobs that ended since the page was opened: each keeps its place and its line, though the server may tell of it no more. */
  private ends: View["ended"] = [];
  /** How tall each row with a line in its place was. */
  private readonly heights = new Map<string, number>();
  /** Since when a card has been waiting to come or go. */
  private since: number | null = null;

  /** The jobs of the block that stand folded into its last row. */
  private folded = new Set<string>();
  /** Whether the groups have headings, as judged when the page was opened (SC22). */
  private headed = false;
  /** The everyday block has its own whenever any other card stands above it, however few. */
  private blockHeaded = false;
  private readonly more = el("li", "jobs-more-row");
  private readonly moreKey = el("button", "quiet-button jobs-more");

  /** `again` draws the page once more, for what waits. */
  constructor(private readonly ctx: ScreenContext, private readonly page: HTMLElement, private readonly looked: Looked, private readonly again: () => void) {
    this.moreKey.type = "button";
    this.moreKey.setAttribute("aria-expanded", "false");   // open, it is off the page
    this.moreKey.addEventListener("click", () => { this.folded.clear(); this.again(); });
    this.more.append(this.moreKey);
    this.lines = new GoneLines(ctx.press, ctx.last.cleared);
  }

  get boxes(): HTMLElement[] { return [this.out.box, ...this.groups.map((g) => g.box)]; }
  row(card: string): CardRow | undefined {
    if (this.folded.delete(card)) this.again();
    return this.rows.get(card);
  }
  /** Whether it is on the page, or will be as the page is next opened. */
  shows(card: string): boolean { return !this.slots.open || this.slots.has(card); }
  /** The next draw is an opening of the page, come back to: the lines that stand stay. */
  forget(): void { this.slots.forget(); this.ends = this.ends.filter((e) => e.card !== null && this.lines.holds(e.card)); this.lines.forget(); }
  /** The page is left. */
  leave(): void { this.lines.leave(); this.forget(); }

  /** Where a card goes as the page is opened: one that is news this visit, or whose job has just ended, with the news.
   *  In the opening all stand together, as on today's page. */
  private groupOf(c: Card, view: View): Group {
    if (c.group === "goal") return c.group;
    // a new everyday job stands on top; one that is on the page moves no more until it is opened again
    if (c.group === "every_day") return (this.slots.open ? this.slots.at(c.card) : undefined) ?? (view.opened === null && this.looked.unused(c) ? "changed" : "every_day");
    if (view.opened !== null) return "projects";
    if (this.looked.of(c.card).size > 0 || (view.ended.some((e) => e.card === c.card) && !going(view, c))) return "changed";
    return "projects";
  }

  /** Puts the cards in the page. Call what it gives back once the rest of the page is drawn, to hold the screen still. */
  draw(sent: View): () => void {
    const { ctx, slots, looked } = this;
    const opening = sent.opened !== null;
    if (!opening) this.ends = [...this.ends.filter((o) => !sent.ended.some((e) => e.card === o.card && e.at === o.at)), ...sent.ended];
    const view = opening ? sent : { ...sent, ended: this.ends };
    const there = new Map(view.cards.map((c) => [c.card, c]));
    this.lines.look(ctx);
    const lines = this.lines.draw(ctx, { ...view, ended: opening ? [] : view.ended }, slots);
    // one that has gone to its place stands here until the page is opened again
    const cards = view.cards.filter((c) => (opening || c.group !== null || slots.has(c.card)) && !lines.has(c.card));
    // those that were begun stand first of the projects; the opening keeps today's order
    const early = (c: Card): number => Number(!opening && this.groupOf(c, view) === "projects" && begun(view, c));
    const wanted = new Map([...cards].sort((a, b) => early(b) - early(a)).map((c) => [c.card, this.groupOf(c, view)]));
    if (!slots.open) this.folded = folding(view, cards.filter((c) => wanted.get(c.card) !== "changed"));
    this.folded.delete(hasHands(view)?.card ?? "");   // the job that has the hands stands outside the fold (ruling 993)
    // a line stands where its row stood
    const placed = new Set(Array.from(lines.keys()).filter((id) => slots.has(id)));
    for (const id of placed) wanted.set(id, slots.at(id)!);
    keepTall(this.heights, this.rows, lines, placed);
    const now = ctx.press.now(), since = this.since ?? now, wait = ctx.press.wait(since), opened = slots.open;
    const stand = slots.take(wanted, wait === 0, placed);
    window.clearTimeout(this.late);
    this.since = slots.waits(wanted) ? since : null;
    const steady = keepStill(this.page, this.rows, (id) => opened && slots.has(id) && !lines.has(id));   // none as the page is opened
    const order = Array.from(stand.values()).flat();
    // a dialog taken off the page tells nobody it closed, and its layer would swallow the next Back
    for (const [id, row] of this.rows) if (!order.includes(id)) row.shut();
    const next = rekey(order, (id) => id, this.rows, (id) => new CardRow(ctx, looked, id));
    for (const [id, row] of this.rows) if (!next.has(id)) looked.drop(row.top);
    for (const [id, row] of next) if (!this.rows.has(id)) looked.follow(row.top);
    this.rows = next;
    for (const id of placed) next.get(id)!.shut();
    // one with no place to keep stands first of what is new
    const loose = Array.from(lines).filter(([id]) => !placed.has(id)).map(([, node]) => node);
    const out = view.away_on !== null && next.has(view.away_on) ? view.away_on : null;
    drawOut(ctx, this.out, view, out === null ? null : next.get(out)!.node);
    for (const g of this.groups) {
      const mine = stand.get(g.group)!.filter((id) => id !== out), ahead = g.group === "changed" ? loose : [];
      const n = mine.length + ahead.length;
      // the block is in no count
      g.title.replaceChildren(...(g.word ? [ctx.word(g.word), ...(g.group === "every_day" ? [] : [" ", el("span", "group-n", String(n))])] : []));
      g.box.hidden = n === 0;
      const folds = g.group === "every_day" ? mine.filter((id) => this.folded.has(id)).length : 0;
      if (folds > 0) setText(this.moreKey, ctx.word(folds === 1 ? "jobs_more" : "many/jobs_more", { n: String(folds) }));
      only(g.list, [...ahead, ...mine.map((id) => lines.get(id) ?? next.get(id)!.node), ...(folds > 0 ? [this.more] : [])]);
    }
    const due = Math.min(this.since === null ? Infinity : wait, this.lines.due);
    if (due < Infinity) this.late = window.setTimeout(this.again, due);
    // everyday jobs aren't counted among the four cards, but their block is a group
    if (!opened) {
      const cards = order.filter((id) => { const c = there.get(id); return !c || !everyDay(c); }).length, filled = this.groups.filter((g) => g.word && !g.box.hidden).length;
      this.headed = !opening && cards >= HEADED_FROM && filled >= 2;
      this.blockHeaded = !opening && this.groups.some((g) => g.group !== "every_day" && !g.box.hidden);
    }
    for (const g of this.groups) g.title.hidden = g.word === null || !(g.group === "every_day" ? this.blockHeaded : this.headed);
    const manyPlaces = new Set(Array.from(next.keys()).flatMap((id) => there.get(id)?.at_place?.id ?? [])).size > 1;
    for (const [id, row] of next) {
      const c = lines.has(id) ? undefined : there.get(id);
      // one that is over stands as it was until it may go, and can't be tapped
      row.node.classList.toggle("over", !c);
      row.node.hidden = this.folded.has(id);
      if (c) { row.node.removeAttribute("inert"); row.draw(c, view, manyPlaces); } else { row.shut(); row.node.setAttribute("inert", ""); }
    }
    return steady;
  }
}

/** A line is as tall as the row it stands for, so that nothing under it moves. Comes while that row is still on the page. */
function keepTall(heights: Map<string, number>, rows: Map<string, CardRow>, lines: Map<string, HTMLElement>, placed: Set<string>): void {
  for (const id of placed) {
    const height = rows.get(id)?.node.getBoundingClientRect().height || heights.get(id);
    if (!height) continue;
    heights.set(id, height);
    lines.get(id)!.style.minHeight = `${height}px`;
  }
}

/** Holds what is on screen where it is while cards come and go: by the card with the focus, or, when none in view has it, on a
 *  scrolled page by the first card in view that `stays`. The browser's own scroll anchoring is off (work.css). */
function keepStill(page: HTMLElement, rows: Map<string, CardRow>, stays: (card: string) => boolean): () => void {
  const at = page.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
  const had = at ? Array.from(rows.values()).find((r) => r.node.contains(at)) : undefined;
  const inView = (r: CardRow): boolean => {
    const box = r.node.getBoundingClientRect();
    return box.bottom > 0 && box.top < window.innerHeight;
  };
  const row = had && (scrolled() === 0 || inView(had)) ? had
    : scrolled() > 0 ? Array.from(rows).find(([id, r]) => stays(id) && inView(r))?.[1] : undefined;
  const was = row?.node.getBoundingClientRect().top ?? 0;
  return () => {
    if (had?.node.isConnected && at && document.activeElement !== at) at.focus({ preventScroll: true });
    if (row?.node.isConnected) scrollPageBy(row.node.getBoundingClientRect().top - was);
  };
}
