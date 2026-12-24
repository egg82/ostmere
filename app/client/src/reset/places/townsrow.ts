// Somebody's row on the town's page: a face, the name and what they are at. Where the player sets their day the row is a button to it.
import { el, place } from "../../ui/dom";
import { dayName } from "../mixes/entry";
import { changeableCard, changeableOn } from "../questions/changeable";
import { face } from "../scene/face";
import type { ScreenContext, View } from "../shell/screen";

export type Person = View["people"][number];
export type Day = View["days"][number];

/** A button to this person's or crew's day. */
export function dayButton(owner: string, open: (owner: string) => void): HTMLButtonElement {
  const button = el("button", "to-person");
  button.type = "button";
  button.dataset["owner"] = owner;
  button.addEventListener("click", () => { open(owner); });
  return button;
}

/** Fills a node with what `make` gives, only when `says` is new: what is under a finger stays the same node. */
export function fill(node: HTMLElement, says: readonly unknown[], make: () => (Node | string)[]): void {
  const shape = JSON.stringify(says);
  if (node.dataset["shape"] === shape) return;
  node.dataset["shape"] = shape;
  node.replaceChildren(...make());
}

export class TownsRow {
  readonly node = el("li", "place-person");
  private main: HTMLElement = el("div", "person-main");
  private taps = false;
  private readonly answers = el("div", "person-answers");
  private readonly pin = el("button", "pin");

  constructor(private readonly ctx: ScreenContext, private readonly id: string, turn: () => void) {
    this.pin.type = "button";
    this.pin.dataset["pin"] = id;
    this.pin.addEventListener("click", turn);
  }

  /** `day`: theirs, where the player can set it. `food`: what their day says of itself. `pinned` is null where a pin is no use. */
  draw(view: View, p: Person, says: { doing: string; food: string; away: boolean; pinned: boolean | null }, day: Day | undefined, open: (owner: string) => void): void {
    const { ctx } = this;
    if (this.taps !== (day !== undefined)) {
      this.taps = day !== undefined;
      this.main.remove();
      this.main = day ? dayButton(day.owner, open) : el("div", "person-main");
    }
    const at = says.away ? p.at_place?.name ?? null : null;
    fill(this.main, [p.name, p.face, p.kept, at, says, day && dayName(ctx, day)], () => {
      const said = el("span", "person-said");
      said.append(el("span", "person-name", says.doing || p.name));
      if (says.food) said.append(" ", el("span", "person-does", says.food));
      if (at !== null) said.append(" ", el("span", "person-at", at));
      if (p.kept !== null) said.append(" ", el("span", "person-kept", p.kept));
      if (day) said.append(" ", el("span", "heard-only", dayName(ctx, day)));
      return [face(ctx.art, this.id, p.face, p.name), said];
    });
    this.pin.textContent = says.pinned ? "★" : "☆";
    this.pin.setAttribute("aria-label", p.name);
    this.pin.setAttribute("aria-pressed", String(says.pinned === true));
    this.pin.hidden = says.pinned === null;
    this.answers.replaceChildren(...changeableOn(view, { person: this.id }).map((c) => changeableCard(ctx, c)));
    this.answers.hidden = this.answers.childElementCount === 0;
    place(this.node, [this.main, this.pin, this.answers]);
  }
}
