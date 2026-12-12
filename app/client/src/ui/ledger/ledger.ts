// The ledger (docs/design/redesign.md, "Ledger"): grouped, each group's label drawn while it has a row: the player's
// stores (Yours), then the threats at them (ui/ledger/threats.ts). A line per store the view lists, the Camp store excepted
// (it is the Camp bar), each from when it first means something (game/page/shown.ts): one that asks something (red, starved
// or carrying an offer), or is falling, full while fed, or covered by a rule. Once drawn a line stays, kept for the
// account (game/account/keeps.ts). A line is white unless it is falling with nothing covering it (game/ledger/cover.ts: a rule drawing
// its store down as it means to covers it), or starved (dry while something waits on it, covered or not); then it is
// red, with its answer right beside it. The store's order card is never built from the line: the first time (the rule's
// lesson may start) its rule shows inline under the line with Show me, which opens the editor and walks it; after that
// the red line carries a quiet mark (until touched) and the player writes the rule in the Rules tab. A card for a
// rising line (cues.risingCard: a side lane's task or a hands build) is marked once the line is full or rising, and
// kept until a rule is set. Nothing stands under a line once a rule watches its store: the row carries that rule's mark
// and taps through to it (ui/ledger/linerule.ts), A full store that
// something still feeds says so and that the extra is lost, never in an alarm's colour; a red line with no order card
// to answer it names what draws on it most, with Edit mix. The first full store the hands fill (game/hands/caphint.ts)
// carries the quiet mark and starts the cap rule's lesson, once writing rules is open; nothing is built from it. The
// first dry store a mix card stopped on (game/hands/dryhint.ts) carries it too and starts the dry store's lesson. A line's
// "full in" and "empty in" are the forecast's (game/page/forecast.ts), so a rule that takes from the store, tops it up or
// stops it short first leaves no time drawn.
// While a mix share is dragged, the lines its cards feed or draw on light up.
import type { LedgerLine, OrderCard, View } from "../../api/types";
import { sample } from "../../game/page/clock";
import { capStore } from "../../game/hands/caphint";
import { dryCue, type DryCue } from "../../game/hands/dryhint";
import { workNeeds } from "../../game/cards/dryneed";
import { largestDrain, offeredCard, risingCard, risingLine } from "../../game/ledger/cues";
import { emptyAt, fullAt } from "../../game/page/forecast";
import { runningMix } from "../../game/mixes/mix";
import { lineRule } from "../../game/ledger/cover";
import { onlyTappedLumps } from "../../game/ledger/lump";
import { pauseNeeds } from "../../game/ledger/pause";
import { fullAndFed, LEDGER_FEATURE, lineJoins, redLine } from "../../game/page/shown";
import { ruleFor, rulesFull, ruleWords } from "../../game/rules/orders";
import { CAP_RULE, DRY_STORE, guided, guidedRule, ruleSubject, ruleWaits } from "../../game/lessons/lessons";
import { readingMs } from "../../game/story/reading";
import { stalled } from "../../game/cards/stall";
import { storyMarks } from "../../game/story/story";
import { UI } from "../../game/page/text";
import { noteOrderShown } from "../../telemetry";
import { el, place, pulse, rekey, setText, tapFeedback } from "../dom";
import { markNew, unmark } from "../feedback/fresh";
import { type Item, LedgerGroups } from "./ledgergroups";
import { capLine, dryLine } from "../lessons/lessonlines";
import { ruleMark, setRuleMark } from "./linerule";
import type { Part, PartContext } from "../part";
import { Threats } from "./threats";

interface Row {
  line: LedgerLine;
  /** The ledger item keyed into the list: the line, then its inline order card. */
  node: HTMLElement;
  box: HTMLElement;
  offer: HTMLElement | null;
  /** What the offer shows, so it is rebuilt only when that changes. */
  offerKey: string;
  amount: HTMLElement;
  rate: HTMLElement;
  eta: HTMLElement;
  edit: HTMLButtonElement;
  /** The rule the row's mark opens (game/ledger/cover.ts, lineRule), or -1. */
  rule: number;
  mark: HTMLButtonElement;
}

/** What a line's inline offer shows: the store's order card on offer, the rule set on its store and test (-1: none),
 * and whether the offer is shown at all. */
interface Offer {
  card: OrderCard | undefined;
  rule: number;
  shown: boolean;
}

export class Ledger implements Part {
  readonly root = el("section", "ledger");
  private readonly list = el("div", "ledger-lines");
  /** Where a phone draws the lines that are red or full, above the task cards (`split`); empty on a desktop. */
  readonly asks = el("div", "ledger-lines ledger-asks");
  private split = false;
  private readonly threats: Threats;
  /** Kinds of one store folded into one row (ledgergroups.ts). */
  private readonly folds: LedgerGroups;
  private readonly yours: HTMLElement;
  private readonly threatsLabel: HTMLElement;
  private rows = new Map<string, Row>();
  private view: View | null = null;
  /** Stores whose order card was offered by the stall rule or a rising line: kept until set, so it does not vanish
   * under a tap or a dip. */
  private readonly kept = new Set<string>();

  constructor(private readonly ctx: PartContext) {
    const { text } = ctx.catalog;
    this.threats = new Threats(ctx);
    this.folds = new LedgerGroups(ctx);
    this.yours = el("h3", "ledger-group", text.get(UI.ledgerYours));
    this.threatsLabel = el("h3", "ledger-group", text.get(UI.ledgerThreats));
    this.root.append(el("h2", "panel-heading", text.get(UI.ledgerHeading)), this.yours, this.list, this.threatsLabel, this.threats.root);
  }

  update(view: View, prev: View | null): void {
    this.view = view;
    const { catalog } = this.ctx;
    const all = view.ledger.filter((l) => l.store !== catalog.campStore && !catalog.stores.get(l.store)?.hidden);
    const offers = new Map(all.map((l) => [l.store, this.offerFor(l, view)]));
    const on = this.ctx.catalog.unlocked(view, "feature", LEDGER_FEATURE);
    const story = storyMarks(catalog, view).stores;
    const cap = guided(CAP_RULE, view, this.ctx.keeps) ? capStore(catalog, view) : null;
    const lines = on ? all.filter((l) => this.drawn(l, view, offers.get(l.store)?.shown === true, story.has(l.store) || cap?.store === l.store)) : [];
    this.threats.update(view, prev);
    const was = new Map((prev?.ledger ?? []).map((l) => [l.store, l]));
    const fresh = new Set(lines.filter((l) => !this.rows.has(l.store)).map((l) => l.store));
    const dry = guided(DRY_STORE, view, this.ctx.keeps) ? dryCue(catalog, view) : null;
    this.rows = rekey(lines, (l) => l.store, this.rows, (l) => this.make(l));
    for (const line of lines) {
      const row = this.rows.get(line.store);
      const offer = offers.get(line.store);
      if (!row || !offer) continue;
      row.line = line;
      row.box.classList.toggle("story", story.has(line.store));   // the story mark (game/story/story.ts)
      this.restyle(row, view, offer, was.get(line.store), prev !== null && fresh.has(line.store), cap?.store === line.store ? cap : null, dry?.store === line.store ? dry : null);
    }
    this.arrange(view.at);
  }

  tick(t: number): void {
    const { format, text } = this.ctx.catalog;
    for (const row of this.rows.values()) {
      const { line } = row;
      const { cap } = line;
      const value = sample(line.segment, t);
      setText(row.amount, format.amount(value, cap));
      const full = fullAndFed(line, t);
      const red = this.red(line);
      const drain = row.offer === null && red ? this.drain(line) : "";
      if (row.box.classList.contains("full") !== full) { row.box.classList.toggle("full", full); this.arrange(t); }
      row.edit.hidden = !drain || row.rule >= 0 || !this.view || runningMix(this.view) === null;
      const eta = full ? text.get(UI.full) : this.eta(line, t);
      setText(row.eta, drain ? `${eta} · ${drain}` : eta);
    }
    this.folds.tick(t);
  }

  /** Draw the red and full lines apart from the rest (`on`, a phone: they sit above the cards, the rest stay with the
   * ledger) or all together. */
  setSplit(on: boolean): void {
    this.split = on;
    this.arrange(this.view?.at ?? 0);
  }

  /** Seat each row in the list or, when split, in `asks` if its line is red or full at `t`; the ledger hides with no
   * line left in it and no threat, and each group's label with its group. */
  private arrange(t: number): void {
    const rest: Item[] = [];
    const asks: HTMLElement[] = [];
    for (const { line, node } of this.rows.values()) {
      if (this.split && (this.red(line) || fullAndFed(line, t))) asks.push(node);
      else rest.push({ line, node });
    }
    place(this.list, this.folds.fold(rest));
    this.folds.tick(t);
    place(this.asks, asks);
    this.yours.hidden = rest.length === 0;
    this.threatsLabel.hidden = this.threats.empty;
    this.root.hidden = rest.length === 0 && this.threats.empty;
  }

  /** Lights the lines these cards feed or draw on (null: none). */
  highlight(cards: string[] | null): void {
    const lit = new Set(cards ?? []);
    for (const row of this.rows.values()) row.box.classList.toggle("lit", row.line.contributions.some((c) => lit.has(c.runner)));
  }

  /** Red as game/page/shown.ts says, except a store that only feeds a bonus (StoreInfo.bonus_bp): running low on it misses
   * the bonus and asks nothing, so it is never drawn as an alarm; and a dry store only the townsfolk wait on (nothing the
   * player runs or has queued takes from it, game/cards/dryneed.ts) reads "ran dry" quietly, in its place, not at the top. */
  private red(line: LedgerLine, view = this.view): boolean {
    if (view === null || this.ctx.catalog.stores.get(line.store)?.bonus_bp != null) return false;
    const starved = line.starved && workNeeds(this.ctx.catalog, view, line.store);
    const falling = line.falling && !onlyTappedLumps(this.ctx.catalog, view, line);   // a tap's inputs, drawn as a rate, are not a drain
    return redLine({ ...line, starved, falling }, view);
  }

  /** The label of what draws on a red line most (a card or a standing action), or "" (cues.largestDrain). */
  private drain(line: LedgerLine): string {
    const { catalog } = this.ctx;
    const runner = this.view ? largestDrain(line, this.view) : null;
    return runner === null ? "" : catalog.runnerLabel(runner, this.view ?? undefined);
  }

  private eta(line: LedgerLine, t: number): string {
    const { text, format } = this.ctx.catalog;
    const bonus = this.ctx.catalog.stores.get(line.store)?.bonus_bp;
    const need = pauseNeeds(line, t, this.ctx.catalog.content.scales.quantity_per_item);   // starved and refilling: it runs dry again
    if (line.starved && (need === null || bonus != null || sample(line.segment, t) <= 0)) return bonus == null ? text.get(UI.starved) : text.fill(UI.unfed, format.figures([bonus]));
    if (need !== null) return text.fill(line.starved ? UI.redry : UI.paused, { n: String(need), store: this.ctx.catalog.storeLabel(line.store) });
    const view = this.view;   // the times are the forecast's: a rule that tops up or takes from the store first leaves none
    const empty = line.falling && view ? emptyAt(view, line.store, t) : null;
    if (empty !== null) return text.fill(UI.empties, { d: format.duration(empty - t) });
    const full = line.net_per_hour > 0 && view ? fullAt(view, line.store, t) : null;
    if (full !== null) return text.fill(UI.fills, { d: format.duration(full - t) });
    return "";
  }

  /** A line is drawn once it joins (game/page/shown.ts) or a story beat waits on it (`story`), and stays: kept for the
   * account, so a reload keeps it too. */
  private drawn(line: LedgerLine, view: View, offered: boolean, story: boolean): boolean {
    const { keeps } = this.ctx;
    if (keeps.ledgerShown(line.store)) return true;
    if (!story && !lineJoins(line, view, offered)) return false;
    keeps.keepLedgerLine(line.store);
    return true;
  }

  /** `arriving`: the line joins the ledger with this view, so it takes its turn in the reveal. `capped`: the line is the
   * cap rule's lesson's subject (game/hands/caphint.ts); `dry`, the dry store's lesson's (game/hands/dryhint.ts). */
  private restyle(row: Row, view: View, offer: Offer, before: LedgerLine | undefined, arriving: boolean, capped: { store: string; soon: boolean } | null, dry: DryCue | null): void {
    const { line } = row;
    const red = this.red(line);
    row.box.classList.toggle("alarm", red || pauseNeeds(line, view.at, this.ctx.catalog.content.scales.quantity_per_item) !== null);
    row.box.classList.toggle("rising", line.net_per_hour > 0);
    const { card, rule, shown } = offer;
    this.inline(row, view, shown ? card : undefined);
    row.rule = lineRule(view, line);
    setRuleMark(row.mark, this.ctx.catalog, view, row.rule);
    row.box.classList.toggle("ruled", row.rule >= 0);
    capLine(row.box, row.line.store, capped !== null, capped?.soon ?? false);
    dryLine(row.box, dry);
    this.hint(row, (capped !== null && [null, CAP_RULE].includes(this.ctx.lesson())) || (dry !== null && [null, DRY_STORE].includes(this.ctx.lesson())) || (shown && card !== undefined && rule < 0 && this.view !== null && !guidedRule(this.view, this.ctx.keeps, card)));
    row.offer?.classList.toggle("calm", !red);
    setText(row.rate, this.ctx.catalog.format.perMinute(line.net_per_hour));
    if (before && this.red(before) && !red) this.ctx.arrivals.effect(row.box, "store", () => pulse(row.box, "settle"), "store");
    if (arriving) this.ctx.arrivals.arrive(row.box, "store", line.store, readingMs(row.node.textContent ?? ""));   // read before the cards
  }

  /** The line's offer now; a card offered by the stall rule or a rising line is kept until a rule is set. */
  private offerFor(line: LedgerLine, view: View): Offer {
    const { catalog } = this.ctx;
    const red = this.red(line);
    const card = offeredCard(catalog, view, line.store);
    const rule = card === undefined ? -1 : ruleFor(view, card);
    if (card && (stalled(this.ctx.streak, card) || (risingCard(catalog, card) && risingLine(line, view.at)))) this.kept.add(line.store);
    if (rule >= 0) this.kept.delete(line.store);
    const shown = card !== undefined && rule < 0 && (red || this.kept.has(line.store)) && !rulesFull(catalog, view);
    return { card, rule, shown };
  }

  /** The quiet mark, until the player touches the line: on a red line a rule could answer once the first rule's lesson
   * is behind, and on the cap rule's or the dry store's line while no other lesson runs. Nothing is offered or built. */
  private hint(row: Row, on: boolean): void {
    const store = row.line.store;
    if (on && !this.ctx.keeps.lineTouched(store)) markNew(row.box, () => this.ctx.keeps.keepLineTouched(store));
    else unmark(row.box);
  }

  /** The line's guide to the first rule's lesson, shown under it while the line is red (or its card kept) and no rule
   * is set on its store and test, and gone when it is not: the card's rule and Show me. */
  private inline(row: Row, view: View, card: OrderCard | undefined): void {
    const { catalog } = this.ctx;
    const words = card ? ruleWords(catalog, view, { when: card.when, then: card.then, unless: [], or_else: [], below_next: false }) : null;
    const guide = card !== undefined && this.view !== null && guidedRule(this.view, this.ctx.keeps, card);
    const waits = guide && ruleWaits(card, this.ctx.lesson(), this.ctx.lessonSubject());   // guided, it waits out another lesson or offer
    const key = card && words && guide && !waits ? `${words.when}|${words.action}` : "";
    if (key === row.offerKey) return;
    row.offerKey = key;
    row.offer?.remove();
    row.offer = null;
    if (key === "" || !card || !words) return;
    const offer = el("div", "line-order");
    const button = el("button", "primary lesson-go", catalog.text.get(UI.lessonShow));
    button.type = "button";
    Object.assign(button.dataset, { teach: "rule-offer" }, ruleSubject(card));
    button.addEventListener("click", () => {
      tapFeedback();
      this.ctx.actions.openRules("new", card.when);   // the rule's lesson: built on the editor
    });
    const sentence = el("p", "rule-sentence");
    const hue = card.then.kind === "tap_card" ? catalog.rank(card.then.card) % 6 : 5;
    sentence.append(el("span", "", words.when), " → ", el("b", `rule-action hue-${hue}`, words.action));
    offer.append(sentence, button);
    row.offer = offer;
    row.node.append(offer);
    if (noteOrderShown(row.line.store)) this.ctx.arrivals.arrive(offer, "store", row.line.store);
  }

  private make(line: LedgerLine): Row {
    const box = el("div", "line");
    const node = el("div", "ledger-item");
    node.append(box);
    const edit = el("button", "line-edit", this.ctx.catalog.text.get(UI.editMix));
    edit.type = "button";
    edit.hidden = true;
    edit.addEventListener("click", () => { tapFeedback(); this.ctx.actions.editMix(null); });
    const row: Row = {
      line, node, box, offer: null, offerKey: "", edit, rule: -1, mark: ruleMark(box, () => row.rule, (i) => this.ctx.actions.openRules(i)),
      rate: el("span", "line-rate"), amount: el("span", "line-amount"), eta: el("span", "line-eta"),
    };
    const name = el("span", "line-name", this.ctx.catalog.storeTitle(line.store));
    name.append(row.mark);
    box.append(name, row.rate, row.amount, row.eta, edit);
    return row;
  }
}
