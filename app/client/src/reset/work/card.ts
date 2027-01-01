// One card: a row, which a tap starts where it can (SC23), and a sheet over the page for what the row has no room for.
import { el, rekey, setText } from "../../ui/dom";
import { HUES, hueOf } from "../mixes/bar";
import type { ScreenContext, View } from "../shell/screen";
import { resultOf, told } from "../party/ended";
import { changeableOn } from "../questions/changeable";
import { queueWay } from "../queue/way";
import { closes } from "../sound/press";
import { fill } from "../places/townsrow";
import { linked, named, prose, ledTo } from "../talk/leads";
import { timeBar } from "./bar";
import { facesOf } from "./who";
import { type Card, going, hasHands, unworked } from "./facts";
import { everyDay } from "./every/day";
import { canTap, tileTap } from "./go";
import { oneMore } from "./run";
import type { Looked } from "./looked";
import { openOver } from "./onesheet";
import { PARTS, type Part } from "./parts";
import { countOf, drawFoot, footOf, givesOf, madeBy, mixHue, needsOf, ring, statesOf } from "./tile";

export class CardRow {
  readonly node = el("li", "work-card");
  /** The row itself: what has to be on screen, whole, for the card to have been seen. */
  readonly top = el("button", "card-tap");
  /** The mark that opens what else the card has to say. */
  readonly more = el("button", "card-more");
  private readonly count = el("span", "card-count");
  private readonly name = el("span", "card-title");
  private readonly place = el("span", "card-place");
  /** Who does somebody else's job. */
  private readonly whose = el("span", "card-whose");
  private readonly upside = el("span", "card-upside");
  private readonly needs = el("span", "card-needs");
  private readonly gives = el("span", "card-gives");
  readonly foot = el("span", "card-foot");
  readonly time = el("span", "foot-time");
  readonly toNext = el("span", "heard-only");
  private readonly dot = el("span", "new-dot");
  /** How its last job ended, in place of what it brings and asks for (SC31). */
  private readonly result = el("span", "card-result");
  private readonly said = el("div", "card-said");
  /** What a card that nobody can be put on has to say, with nothing to open. */
  private readonly why = el("div", "card-why");
  private readonly sheet = el("dialog", "sheet card-sheet");
  private readonly sheetName = el("h3", "sheet-name");
  private readonly at = el("p", "sheet-at");
  private readonly good = el("p", "sheet-upside");
  private readonly tally = el("p", "sheet-tally");
  private readonly body = el("div", "card-body");
  private readonly actions = el("div", "sheet-actions");
  private readonly way;
  private readonly go;
  private readonly bar;
  private readonly who;
  private parts: Part[] = [];
  /** The parts' lines that stand on the closed card, and where each goes back to. */
  private out: { said: HTMLElement; home: HTMLElement; next: Element | null }[] = [];
  private shown: { card: Card; view: View; placed: boolean } | null = null;
  private open = false;
  /** A link led to it: it glows until the next press. */
  private found = false;

  /** `here`: the place whose page this is on. */
  constructor(private readonly ctx: ScreenContext, private readonly looked: Looked, private readonly id: string, private readonly here: string | null = null) {
    this.top.type = this.more.type = "button";
    this.top.dataset["card"] = this.more.dataset["card"] = id;
    this.more.setAttribute("aria-expanded", "false");
    this.more.setAttribute("aria-haspopup", "dialog");
    this.way = queueWay(ctx, () => { this.show(); });
    this.bar = timeBar(ctx);
    this.who = facesOf(ctx);
    const head = el("span", "card-head");
    head.append(this.name, "\u00a0", this.count);   // a count stays behind the name's last word (1116)
    const facts = el("span", "card-facts");
    facts.append(this.result, this.upside, this.needs, this.gives);
    this.foot.append(this.time);
    this.top.append(head, facts, this.bar.node, this.toNext, this.foot, this.who.node);
    this.go = tileTap(ctx, this.node, this.top, { open: () => { this.show(); }, started: (card) => { looked.opened(card); this.redraw(); } });
    const close = el("button", "quiet-button", ctx.word("close"));
    close.type = "button";
    closes(close);
    close.addEventListener("click", () => { this.sheet.close(); });
    this.actions.append(close);
    this.sheet.append(this.sheetName, this.at, this.good, this.tally, this.body, this.actions);
    this.sheet.addEventListener("click", (e) => { if (e.target === this.sheet) this.sheet.close(); });
    // a name tapped in the sheet leads to a page the sheet would cover
    this.sheet.addEventListener("click", (e) => { if ((e.target as Element).closest(".way")) this.sheet.close(); }, true);
    this.sheet.addEventListener("close", () => { this.closed(); });
    this.said.append(this.go.said, this.way.said);
    this.node.append(this.top, this.place, this.whose, this.dot, this.way.button, this.more, this.why, this.said, this.sheet);
    this.more.addEventListener("click", () => { this.show(); });
  }

  /** `placed`: the cards on the page are in more than one place. */
  draw(card: Card, view: View, placed = false): void {
    this.shown = { card, view, placed };
    const { ctx } = this;
    const goal = card.group === "goal";   // only there to be read: it waits, and a tap only opens it
    const waiting = view.others_jobs.includes(card.card);   // another's job, the player's to start or send (SC72)
    // otherwise another's job takes no press; a setting on it is still the player's (SC30)
    const fixed = goal || card.theirs !== null && !waiting && card.settings.length === 0;
    // while a job has the hands the bar's colour is that job's alone: no line of the mix has one (1000)
    const hands = goal ? undefined : hasHands(view)?.card;
    const changes = this.looked.marked(card.card), can = !fixed && canTap(view, card), hue = hands === undefined ? mixHue(view, card) : null;
    setText(this.name, card.name);
    setText(this.sheetName, card.name);
    this.more.setAttribute("aria-label", `${ctx.word("more")}: ${card.name}`);
    const count = countOf(ctx, card, changes);
    // a mark with no count of its own stands in the name, so that it wraps with the last word
    if (count[0] === "") this.name.append(...count.slice(1));
    this.count.replaceChildren(...(count[0] === "" ? [] : count));
    const every = everyDay(card);
    this.node.classList.toggle("every-day", every);
    for (const line of [this.upside, this.good]) {
      setText(line, card.upside ?? "");
      line.hidden = card.upside === null;
    }
    // on the row what it gives says what it is good for
    this.upside.hidden ||= madeBy(view, card).length > 0;
    if (unworked(card)) {
      setText(this.upside, ctx.word("nobody_row"));
      this.upside.hidden = false;
    }
    const tally = card.times ? ctx.word("times_done", { n: String(card.times) }) : "";
    setText(this.tally, tally);   // a row has no line for it
    this.tally.hidden = tally === "";
    const at = card.at_place && card.at_place.id !== this.here ? card.at_place : null;
    // under the tile and not on it: the name opens its page (SC2), and a button holds no button. Kept while it says the same.
    const where = placed && at ? named(ctx, view, "place", at.id, at.name) : "";
    const same = typeof where === "string" ? where : where.textContent;
    if (this.place.textContent !== same) this.place.replaceChildren(where);
    this.whose.replaceChildren(...((waiting ? null : card.theirs) ?? []).flatMap((t, i) => [i === 0 ? "" : ", ", named(ctx, view, "person", t.id, t.name, this.here)]));
    this.needs.replaceChildren(...needsOf(ctx, view, card, changes).flatMap((n) => [n, " "]));
    this.result.replaceChildren(...(view.opened === null && !going(view, card) ? resultOf(ctx, told(view).filter((e) => e.card === card.card)) : []));
    this.result.hidden = this.result.childElementCount === 0;
    this.needs.hidden = !this.result.hidden || this.needs.childElementCount === 0;
    this.gives.replaceChildren(...givesOf(ctx, view, card).flatMap((n) => [n, " "]));
    this.gives.hidden = !this.result.hidden || this.gives.childElementCount === 0;
    const next = !fixed && hands !== card.card && oneMore(view, card)?.starts === false;
    drawFoot(ctx, this, footOf(ctx, view, card), next);
    this.more.hidden = fixed && changeableOn(view, { card: card.card }).length === 0;
    this.top.disabled = fixed && !goal;
    this.node.classList.toggle("goal", goal);
    const states = goal ? { running: false, ready: false, busy: false, unready: true } : statesOf(view, card, can, next);
    for (const [name, is] of Object.entries(states)) this.node.classList.toggle(name, is);
    this.node.classList.toggle("needs-home", card.needs_home);
    this.node.classList.toggle("by-mix", hue !== null);
    for (let i = 0; i < HUES; i++) this.node.classList.toggle(hueOf(i), hueOf(i) === hue);
    this.way.draw(card, view);
    this.go.draw(card, view);
    this.bar.draw(card, view);
    this.who.draw(card, view);
    this.node.classList.toggle("hands", hands === card.card);
    this.node.classList.toggle("aside", hands !== card.card && hue === null);   // orange is the hands' alone (1006)
    this.node.classList.toggle("build", !this.who.node.hidden);
    this.why.hidden = !card.in_sight;
    fill(this.why, [card.in_sight, card.paragraphs, ledTo(view, card.links), this.here], () => (card.in_sight ? prose(ctx, view, card.paragraphs, card.links, this.here) : []));
    this.dot.hidden = changes.size === 0;
    const unsaid = changes.has("need_met") && this.needs.querySelector(".part-new") === null;
    this.dot.replaceChildren(...(changes.has("first_shown") ? [el("span", "heard-only", ctx.word("new_entry"))] : unsaid ? [el("span", "heard-only", ctx.word("need_met"))] : []));
    this.node.classList.toggle("marked", changes.size > 0);
    ring(this.node, card, view);
    if (this.found) this.node.classList.add("glow");
    if (!this.open) return;
    // a button holds no button: the names on the tile that lead somewhere lead there from here
    const links = [...(at ? [{ to: "place" as const, id: at.id, words: at.name }] : []), ...(card.unmet_link ? [card.unmet_link] : [])];
    fill(this.at, ledTo(view, links), () => [...(at ? [named(ctx, view, "place", at.id, at.name), " "] : []),
      ...(card.unmet_link ? linked(ctx, view, card.unmet_link.words, [card.unmet_link]) : [])]);
    for (const p of this.parts) p.draw({ card, view, changes, here: this.here });
  }

  /** Opens what the tile has no room for, over the page, so that no other tile moves. */
  show(): void {
    if (this.open || !this.shown) return;
    this.open = true;
    this.more.setAttribute("aria-expanded", "true");
    this.move();
    if (this.parts.length === 0) {
      this.parts = PARTS.map((make) => make(this.ctx));
      this.body.append(...this.parts.map((p) => p.node));
    }
    this.looked.opened(this.id);
    this.redraw();
    openOver(this.node, this.sheet);
  }

  /** Brings the tile into view and lets it glow (a link led here). The sheet stays shut, so one Back goes back, unless the press was to open it. */
  bring(open = false): void {
    this.node.scrollIntoView({ block: "center" });
    this.top.focus({ preventScroll: true });
    this.found = true;
    this.redraw();
    document.addEventListener("pointerdown", () => { this.found = false; this.redraw(); }, { capture: true, once: true });
    if (open) this.show();
  }

  /** The card is over: its sheet goes with it. */
  shut(): void { if (this.open) this.sheet.close(); }

  private closed(): void {
    this.open = false;
    this.node.append(this.sheet);
    this.more.setAttribute("aria-expanded", "false");
    this.move();
  }

  /** An answer still to come is read on the closed card. A line that is there already has been read, and stays with its button. */
  private move(): void {
    if (this.open) {
      for (const { said, home, next } of this.out.reverse()) home.insertBefore(said, next);
      this.out = [];
      return;
    }
    for (const { said } of this.parts) {
      if (!said || said.textContent !== "") continue;
      this.out.push({ said, home: said.parentElement!, next: said.nextElementSibling });
      this.said.append(said);
    }
  }

  private redraw(): void {
    if (this.shown) this.draw(this.shown.card, this.shown.view, this.shown.placed);
  }
}

/** The rows of these cards: a card that had one keeps it, and `looked` is told which are on the page. A new one is still to be drawn. */
export function rowsOf(ctx: ScreenContext, looked: Looked, rows: Map<string, CardRow>, cards: Card[], opening: boolean, here: string | null = null): Map<string, CardRow> {
  // a dialog taken off the page tells nobody it closed, and its layer would swallow the next Back
  for (const [id, row] of rows) if (!cards.some((c) => c.card === id)) row.shut();
  const next = rekey(cards, (c) => c.card, rows, (c) => new CardRow(ctx, looked, c.card, here));
  for (const [key, row] of rows) if (!next.has(key)) looked.drop(row.top);
  for (const [key, row] of next) if (!rows.has(key)) looked.follow(row.top);
  looked.take(cards, opening);
  return next;
}
