// Somebody's tile on the town's page, and the button to a day.
import { el } from "../../ui/dom";
import { hueOf } from "../mixes/bar";
import { noMixOn, stalled } from "../mixes/facts";
import { dayName } from "../mixes/entry";
import { WHOLE } from "../mixes/shares";
import { face } from "../scene/face";
import type { ScreenContext, View } from "../shell/screen";
import { shortBy } from "../work/facts";
import { priceOf } from "../work/tile";
import { hurtNow, keptBy } from "../party/hurt";
import { idleDay, idleSaid } from "./idle";
import { opens } from "../sound/press";
import { TOWN } from "./town";

export type Person = View["people"][number];
export type Day = View["days"][number];

/** A button to this person's or crew's day. */
export function dayButton(owner: string, open: (owner: string) => void): HTMLButtonElement {
  const button = el("button", "to-person");
  button.type = "button";
  button.dataset["owner"] = owner;
  opens(button);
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

/** When they are home, or what the town says of why they have no work, or the place they live at. */
const offWhy = (ctx: ScreenContext, view: View, p: Person): string =>
  keptBy(ctx, view, p.person, true) ?? p.kept ?? (p.at_place?.id === TOWN ? null : p.at_place?.name) ?? "";

/** Somebody's tile on Town: their face and name, why they stand idle, "Hurt" or why they have no work for now under it, and the split of a mix of their own. A press opens their day. */
export class TownsTile {
  readonly node = el("li", "town-tile");
  private readonly main = el("button", "person-main");

  /** Whose day a press opens: a crew of one's is under the crew's id, and somebody with none has their own. */
  private owner: string;

  constructor(private readonly ctx: ScreenContext, private readonly id: string, open: (owner: string) => void) {
    this.owner = id;
    this.main.type = "button";
    this.main.dataset["person"] = id;
    opens(this.main);
    this.main.addEventListener("click", () => { open(this.owner); });
    this.node.append(this.main);
  }

  /** `day`: theirs, where the player can set it. `onOwn`: they are on a mix of their own. */
  draw(view: View, p: Person, day: Day | undefined, onOwn: boolean): void {
    this.owner = day?.owner ?? this.id;
    const own = onOwn ? day : undefined;
    const { ctx } = this, mix = own && own.job === null && !noMixOn(own) ? mixOf(view, own) : undefined;
    const split = mix?.parts.map((x) => x.share) ?? [], still = own && mix ? stalled(ctx, view, own, mix.parts) : [];
    const hurt = hurtNow(ctx, view, p.person) !== null, idle = p.stands_idle && !hurt ? idleSaid(ctx, view, idleDay(view, p)) : "", off = p.day_off && !hurt;
    const why = p.no_work && !hurt ? offWhy(ctx, view, p) : "";
    this.main.classList.toggle("greyed", p.no_work);
    fill(this.main, [p.name, p.face, idle, off, hurt, why, split, still, mix?.retired?.id], () => {
      const pic = face(ctx.art, this.id, p.face, p.name, idle !== "");
      pic.classList.toggle("hurt-mark", hurt);
      const nodes: Node[] = [pic, el("span", "person-name", p.name)];
      if (hurt) nodes.push(el("span", "person-hurt", ctx.word("hurt_short")));
      if (idle) nodes.push(el("span", "person-idle", idle));
      if (off) nodes.push(el("span", "person-idle", ctx.word("off_short")));
      if (why) nodes.push(el("span", "person-idle", why));
      if (split.length > 0) {
        const at = el("span", mix?.retired ? "person-mix stopped" : "person-mix");
        at.append(splitBar(split, still));
        nodes.push(at);
      }
      return nodes;
    });
  }
}
