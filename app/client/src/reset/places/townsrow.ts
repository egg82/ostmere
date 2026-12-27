// Somebody's row on the town's page: a face, the name and what they are at. Where the player sets their day the row is a button to it.
import { el, only, place } from "../../ui/dom";
import { hueOf } from "../mixes/bar";
import { stalled } from "../mixes/facts";
import { dayName } from "../mixes/entry";
import { noMixOn } from "../mixes/facts";
import { WHOLE } from "../mixes/shares";
import { changeableOn, decidedRows, type Decided } from "../questions/changeable";
import { face } from "../scene/face";
import type { ScreenContext, View } from "../shell/screen";
import { timeBar } from "../work/bar";
import { shortBy } from "../work/facts";
import { givesOf, priceOf } from "../work/tile";
import { idleDay, idleSaid } from "./idle";

export type Person = View["people"][number];
export type Day = View["days"][number];

/** A button to this person's or crew's day. */
export function dayButton(owner: string, open: (owner: string) => void): HTMLButtonElement {
  const button = el("button", "to-person");
  button.type = "button";
  button.dataset["owner"] = owner;
  button.addEventListener("click", () => { open(button.dataset["owner"]!); });
  return button;
}

/** A line for each job of theirs that waits for a store: its name, and each store that is short as a card's price prints it (SC24). */
export function shortJobs(ctx: ScreenContext, view: View, p: Person): HTMLElement[] {
  return p.short_jobs.flatMap((id) => view.cards.filter((c) => c.card === id)).map((card) => {
    const line = el("span", "person-does");
    line.append(`${card.name} `, ...card.price.filter((price) => shortBy(price) > 0).map((price) => priceOf(ctx, view, price)));
    return line;
  });
}

/** What each filled node says. Not on the node: a control is found again by its data attributes (shell/focus.ts). */
const shapes = new WeakMap<HTMLElement, string>();

/** Fills a node with what `make` gives, only when `says` is new: what is under a finger stays the same node. */
export function fill(node: HTMLElement, says: readonly unknown[], make: () => (Node | string)[]): void {
  const shape = JSON.stringify(says);
  if (shapes.get(node) === shape) return;
  shapes.set(node, shape);
  node.replaceChildren(...make());
}

/** The mix a day is on: its name, and its split under it. */
function mixOf(view: View, day: Day): View["mixes"][number] | undefined {
  return view.mixes.find((m) => m.mix === (day.running ?? day.active));
}

/** Fills the button to a day: `lead`, then the day's mix, and whose day it is for who can't see the row. `beside` is given by a row that says
 *  what they are doing, with the job that it is, or null: a mix that is that job alone, or has no job at all, is not said again, since an
 *  emptied mix is named "idle". No mix that gets none of the day is said (814). While
 *  a crew has them "with {crew}" stands there, and the button opens that crew's day (811). */
export function fillDay(ctx: ScreenContext, view: View, button: HTMLElement, day: Day, says: readonly unknown[], lead: () => Node[], beside?: string | null): void {
  const held = day.job !== null;   // a job that has the day is all the row says, as of a mix that is that job alone (SC72)
  const crew = held ? undefined : view.days.find((d) => d.owner === day.crew_has), by = crew ? ctx.word("with_crew", { crew: crew.name }) : "";
  button.dataset["owner"] = crew?.owner ?? day.owner;
  const on = held || noMixOn(day) ? undefined : mixOf(view, day), [first, ...rest] = on?.parts ?? [];
  const said = beside !== undefined && rest.length === 0 && (!first || first.kind === "card" && first.card === beside);
  const mix = said ? undefined : on, split = mix?.parts.map((p) => p.share) ?? [], whose = dayName(ctx, day);
  const still = mix ? stalled(ctx, view, day, mix.parts) : [];
  fill(button, [says, mix?.name, split, still, mix?.retired?.id, whose, by], () => {
    const nodes = [...lead()];
    if (mix) {
      const at = el("span", mix.retired ? "person-mix stopped" : "person-mix"), bar = el("span", "mix-split");
      bar.setAttribute("aria-hidden", "true");
      bar.append(...split.map((share, i) => {
        const part = el("span", `${hueOf(i)}${still[i] ? " faded" : ""}`);
        part.style.flexGrow = String(share / WHOLE);
        return part;
      }));
      at.append(mix.name, bar);
      nodes.push(at);
    }
    if (by) nodes.push(el("span", "person-mix person-with", by));
    nodes.push(el("span", "heard-only", whose));
    return nodes;
  });
}

export class TownsRow {
  readonly node = el("li", "place-person");
  private main: HTMLElement = el("div", "person-main");
  private taps = false;
  private decided = new Map<string, Decided>();
  private readonly answers = el("div", "person-answers");
  private readonly pin = el("button", "pin");
  private readonly work = el("span", "person-work");
  private readonly gives = el("span", "person-gives");
  private readonly bar: ReturnType<typeof timeBar>;

  constructor(private readonly ctx: ScreenContext, private readonly id: string, turn: () => void) {
    this.pin.type = "button";
    this.pin.dataset["pin"] = id;
    this.pin.addEventListener("click", turn);
    this.bar = timeBar(ctx);
    this.work.append(this.bar.node, this.gives);
  }

  /** The bar of the job they are on, and what it brings. */
  private brings(view: View, id: string | null): void {
    const card = view.cards.find((c) => c.card === id);
    this.work.hidden = !card;
    if (!card) return;
    this.bar.draw(card, view);
    const rows = givesOf(this.ctx, view, card);
    fill(this.gives, rows.map((n) => [n.className, n.textContent]), () => rows);
  }

  /** `day`: theirs, where the player can set it. `pinned` is null where a pin is no use, and its star
   *  shows only while `pinning`. */
  draw(view: View, p: Person, says: { doing: string; away: boolean; pinned: boolean | null; pinning: boolean }, day: Day | undefined, open: (owner: string) => void): void {
    const { ctx } = this;
    if (this.taps !== (day !== undefined)) {
      this.taps = day !== undefined;
      this.main.remove();
      this.main = day ? dayButton(day.owner, open) : el("div", "person-main");
    }
    const at = says.away ? p.at_place?.name ?? null : null;
    // what they do says "idle" too, so their name stands alone over the word
    const idle = p.stands_idle ? idleSaid(ctx, view, idleDay(view, p)) : "";
    const short = shortJobs(ctx, view, p);
    const lead = (): Node[] => {
      const said = el("span", "person-said");
      said.append(el("span", "person-name", (!idle && says.doing) || p.name));
      if (idle) said.append(" ", el("span", "person-idle", idle));
      if (at !== null) said.append(" ", el("span", "person-at", at));
      if (p.kept !== null) said.append(" ", el("span", "person-kept", p.kept));
      said.append(this.work, ...short);
      return [face(ctx.art, this.id, p.face, p.name, p.stands_idle), said];
    };
    const shown = [p.name, p.face, p.kept, at, says, p.card, idle, short.map((n) => n.textContent)];
    if (day) fillDay(ctx, view, this.main, day, shown, lead, p.card);
    else fill(this.main, shown, lead);
    this.brings(view, p.card);
    this.pin.textContent = says.pinned ? "★" : "☆";
    this.pin.setAttribute("aria-label", p.name);
    this.pin.setAttribute("aria-pressed", String(says.pinned === true));
    this.pin.hidden = says.pinned === null || !says.pinning;
    this.decided = decidedRows(ctx, changeableOn(view, { person: this.id }), this.decided);
    only(this.answers, Array.from(this.decided.values(), (r) => r.node));
    this.answers.hidden = this.answers.childElementCount === 0;
    place(this.node, [this.main, this.pin, this.answers]);
  }
}
