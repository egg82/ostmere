// Somebody's tile on the town's page, the button to a day, and what their sheet (sheet.ts) says of them.
import { el } from "../../ui/dom";
import { hueOf } from "../mixes/bar";
import { noMixOn, stalled } from "../mixes/facts";
import { dayName } from "../mixes/entry";
import { WHOLE } from "../mixes/shares";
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

/** A split as a bar, the part of a job that can't run dimmed. */
function splitBar(split: readonly number[], still: readonly boolean[]): HTMLElement {
  const bar = el("span", "mix-split");
  bar.setAttribute("aria-hidden", "true");
  bar.append(...split.map((share, i) => {
    const part = el("span", `${hueOf(i)}${still[i] ? " faded" : ""}`);
    part.style.flexGrow = String(share / WHOLE);
    return part;
  }));
  return bar;
}

/** Fills the button to a day: `lead`, then the day's mix, and whose day it is for who can't see the row. A head, which has its group's
 *  name, is not `named` by the mix. No mix that gets none of the day is said (814). While
 *  a crew has them "with {crew}" stands there, and the button opens that crew's day (811). */
export function fillDay(ctx: ScreenContext, view: View, button: HTMLElement, day: Day, says: readonly unknown[], lead: () => Node[], named = true): void {
  const held = day.job !== null;   // a job that has the day is all the row says, as of a mix that is that job alone (SC72)
  const crew = held ? undefined : view.days.find((d) => d.owner === day.crew_has), by = crew ? ctx.word("with_crew", { crew: crew.name }) : "";
  button.dataset["owner"] = crew?.owner ?? day.owner;
  const mix = held || noMixOn(day) ? undefined : mixOf(view, day), split = mix?.parts.map((p) => p.share) ?? [], whose = dayName(ctx, day);
  const still = mix ? stalled(ctx, view, day, mix.parts) : [];
  fill(button, [says, mix?.name, split, still, mix?.retired?.id, whose, by], () => {
    const nodes = [...lead()];
    if (mix && (named || split.length > 0)) {
      const at = el("span", mix.retired ? "person-mix stopped" : "person-mix");
      at.append(...(named ? [mix.name] : []), splitBar(split, still));
      nodes.push(at);
    }
    if (by) nodes.push(el("span", "person-mix person-with", by));
    nodes.push(el("span", "heard-only", whose));
    return nodes;
  });
}

/** The bar of the job they are on, and what it brings. */
export function atWork(ctx: ScreenContext): { node: HTMLElement; draw(view: View, card: string | null): void } {
  const node = el("span", "person-work"), gives = el("span", "person-gives"), bar = timeBar(ctx);
  node.append(bar.node, gives);
  return {
    node,
    draw: (view, id) => {
      const card = view.cards.find((c) => c.card === id);
      node.hidden = !card;
      if (!card) return;
      bar.draw(card, view);
      const rows = givesOf(ctx, view, card);
      fill(gives, rows.map((n) => [n.className, n.textContent]), () => rows);
    },
  };
}

/** What their words under the face are made from. */
export function factsOf(ctx: ScreenContext, view: View, p: Person, away: boolean): { idle: string; at: string | null; short: HTMLElement[]; shape: unknown[] } {
  const idle = p.stands_idle ? idleSaid(ctx, view, idleDay(view, p)) : "";
  const at = away ? p.at_place?.name ?? null : null, short = shortJobs(ctx, view, p);
  return { idle, at, short, shape: [p.name, p.face, p.kept, at, p.card, idle, short.map((n) => n.textContent)] };
}

/** `first`, then whether they are idle, where they are and why they are kept, the job's bar and what waits for a store. */
export function saidOf(first: HTMLElement | null, p: Person, facts: ReturnType<typeof factsOf>, work: HTMLElement): HTMLElement {
  const said = el("span", "person-said");
  if (first) said.append(first);
  if (facts.idle) said.append(" ", el("span", "person-idle", facts.idle));
  if (facts.at !== null) said.append(" ", el("span", "person-at", facts.at));
  if (p.kept !== null) said.append(" ", el("span", "person-kept", p.kept));
  said.append(work, ...facts.short);
  return said;
}

/** Somebody's tile on Town: their face and name, "idle" under it, and the split of a mix of their own. A press opens their sheet. */
export class TownsTile {
  readonly node = el("li", "town-tile");
  private readonly main = el("button", "person-main");

  constructor(private readonly ctx: ScreenContext, private readonly id: string, press: () => void) {
    this.main.type = "button";
    this.main.dataset["person"] = id;
    this.main.setAttribute("aria-haspopup", "dialog");
    this.main.addEventListener("click", press);
    this.node.append(this.main);
  }

  /** `own`: their day, where they are on a mix of their own. */
  draw(view: View, p: Person, own: Day | undefined): void {
    const { ctx } = this, mix = own && own.job === null && !noMixOn(own) ? mixOf(view, own) : undefined;
    const split = mix?.parts.map((x) => x.share) ?? [], still = own && mix ? stalled(ctx, view, own, mix.parts) : [];
    fill(this.main, [p.name, p.face, p.stands_idle, split, still, mix?.retired?.id], () => {
      const nodes: Node[] = [face(ctx.art, this.id, p.face, p.name, p.stands_idle), el("span", "person-name", p.name)];
      if (p.stands_idle) nodes.push(el("span", "person-idle", ctx.word("idle")));
      if (split.length > 0) {
        const at = el("span", mix?.retired ? "person-mix stopped" : "person-mix");
        at.append(splitBar(split, still));
        nodes.push(at);
      }
      return nodes;
    });
  }
}
