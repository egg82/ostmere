// The player's own needs that are on: a chip each, its word over what it costs. It is a state, not a control.
import { el } from "../../ui/dom";
import type { View } from "../shell/screen";

export class FeltRow {
  readonly node = el("ul", "felt");

  /** `whole`: a scene has the goal alone. */
  draw(view: View, whole: boolean): void {
    this.node.hidden = !whole || view.felt.length === 0;
    this.node.replaceChildren(...view.felt.map((f) => {
      const chip = el("li", "chip");
      chip.dataset["tone"] = f.tone;
      chip.append(el("span", "chip-word", f.name), " ", el("span", "chip-cost", f.costs_now));
      return chip;
    }));
  }
}
