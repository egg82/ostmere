// The needs that are on, the player's own in the opening and the town's after it: a chip each, its word over what it costs. It is a state,
// not a control; under them, what has run out behind it, which in the opening leads to what gives some.
import { el } from "../../ui/dom";
import { fill } from "../places/townsrow";
import type { ScreenContext, View } from "../shell/screen";
import { leads, pageOf } from "../talk/leads";

export class FeltRow {
  readonly node = el("ul", "felt");

  constructor(private readonly ctx: ScreenContext) {}

  /** `whole`: a scene has the goal alone. */
  draw(view: View, whole: boolean): void {
    this.node.hidden = !whole || view.felt.length === 0;
    fill(this.node, [view.felt, view.felt.map((f) => f.need_out?.leads && pageOf(view, f.need_out.leads))], () => view.felt.map((f) => {
      const chip = el("li", "chip");
      chip.dataset["tone"] = f.tone;
      chip.append(el("span", "chip-word", f.name), " ", el("span", "chip-cost", f.costs_now));
      if (f.need_out) chip.append(" ", this.outLine(view, f.need_out));
      return chip;
    }));
  }

  private outLine(view: View, out: NonNullable<View["felt"][number]["need_out"]>): HTMLElement {
    const go = out.leads && leads(this.ctx, view, out.leads);
    if (!go) return el("span", "chip-out", out.text);
    const button = el("button", "chip-out goes", out.text);
    button.type = "button";
    button.addEventListener("click", go);
    return button;
  }
}
