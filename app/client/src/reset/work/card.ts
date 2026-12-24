// One card: closed, its name, its place and the one thing that matters now (SC23); a tap opens it where it is.
import { el, setText } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { endedNodes } from "../party/ended";
import { queueWay } from "../queue/way";
import { linked, named } from "../talk/leads";
import { timeBar } from "./bar";
import { factOf, held, type Card } from "./facts";
import { ring } from "./glow";
import { startWay } from "./go";
import type { Looked } from "./looked";
import { mark, markOf } from "./mark";
import { PARTS, type Part } from "./parts";

export class CardRow {
  readonly node = el("li", "work-card");
  readonly head = el("button", "card-head");
  private readonly name = el("span", "card-name");
  private readonly times = el("span", "card-times");
  /** What has to be on screen, whole, for the card to have been seen. */
  readonly top = el("div", "card-top");
  private readonly under = el("div", "card-under");
  /** How its last job ended, seen with the card closed too (SC31). */
  private readonly ended = el("div", "card-ended");
  private readonly notes = el("div", "card-notes");
  private readonly body = el("div", "card-body");
  private readonly way;
  private readonly go;
  private readonly bar;
  private parts: Part[] = [];
  /** The parts' lines that stand on the closed card, and where each goes back to. */
  private out: { said: HTMLElement; home: HTMLElement; next: Element | null }[] = [];
  private shown: { card: Card; view: View } | null = null;
  private open = false;

  /** `here`: the place whose page this is on. */
  constructor(private readonly ctx: ScreenContext, private readonly looked: Looked, id: string, private readonly here: string | null = null) {
    const title = el("h3", "card-title");
    this.head.type = "button";
    this.head.dataset["card"] = this.top.dataset["card"] = id;
    this.head.setAttribute("aria-expanded", "false");
    this.head.append(this.name, this.times);
    title.append(this.head);
    this.top.append(title, this.under);
    this.body.hidden = true;
    this.way = queueWay(ctx);
    this.go = startWay(ctx, (card) => { looked.opened(card); this.redraw(); });
    this.bar = timeBar(ctx);
    this.node.append(this.top, this.go.button, this.way.button, this.bar.node, this.go.said, this.way.said, this.notes, this.ended, this.body);
    this.head.addEventListener("click", () => { this.toggle(id); });
  }

  draw(card: Card, view: View): void {
    this.shown = { card, view };
    const { ctx } = this;
    const changes = this.looked.marked(card.card), opening = view.opened !== null;
    setText(this.name, card.name);
    setText(this.times, card.times ? ` ${card.times}` : "");
    const place = el("span", "card-place");
    if (changes.has("first_shown")) place.append(mark(ctx, "first_shown"));
    if (card.at_place && card.at_place.id !== this.here) {
      const at = el("span");
      at.append(named(ctx, view, "place", card.at_place.id, card.at_place.name));
      place.append(at);
    }
    if (opening && card.stages.length > 1) {
      place.append(el("span", "card-stage", ctx.word("amount", { n: String(card.stages.filter((s) => s.done).length), cap: String(card.stages.length) })));
    } else if (changes.has("new_stage") && card.stages.length > 1) {
      place.append(el("span", "card-stage", ctx.word("stage_of", { n: String(card.stage), all: String(card.stages.length) })));
    }
    const fact = factOf(ctx, view, card);
    const said = el("span", `card-fact ${fact.shape}`);
    if (!changes.has("first_shown")) said.append(...markOf(ctx, changes, "new_stage", "need_met", "price"));
    this.way.draw(card, view);
    this.go.draw(card, view, this.open);
    const plain = opening && fact.shape === "open" && card.matters === "nothing" && !held(view, card);
    if (!plain || (this.go.button.hidden && this.way.button.hidden)) {
      const words = el("span", "fact-words");
      words.append(...linked(ctx, view, fact.text, card.unmet_link?.words === fact.text ? [card.unmet_link] : []));
      said.append(words);
    }   // the button beside it says as much
    this.under.replaceChildren(place, " ", said);
    this.bar.draw(card, view);
    this.node.classList.toggle("marked", changes.size > 0);
    ring(this.node, card, view);
    ctx.notes.put(this.notes, ctx.notes.beside(ctx, view, "card", card.card));
    this.ended.replaceChildren(...(view.opened === null ? endedNodes(ctx, view, card.card) : []));
    this.ended.hidden = this.ended.childElementCount === 0;
    if (this.open) for (const p of this.parts) p.draw({ card, view, changes, here: this.here });
  }

  /** Opens it, and brings its head to the top of the screen. */
  show(): void {
    if (!this.open) this.head.click();
    this.head.focus({ preventScroll: true });
    this.head.scrollIntoView({ block: "start" });
  }

  private toggle(id: string): void {
    this.open = !this.open;
    this.head.setAttribute("aria-expanded", String(this.open));
    this.body.hidden = !this.open;
    if (!this.shown) return;
    this.move();
    if (!this.open) { this.go.draw(this.shown.card, this.shown.view, false); return; }
    if (this.parts.length === 0) {
      this.parts = PARTS.map((make) => make(this.ctx));
      this.body.append(...this.parts.map((p) => p.node));
    }
    this.looked.opened(id);
    this.redraw();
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
      this.node.insertBefore(said, this.notes);
    }
  }

  private redraw(): void {
    if (this.shown) this.draw(this.shown.card, this.shown.view);
  }
}
