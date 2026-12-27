// The needs that are on, the player's own in the opening and the town's after it: a chip each, its word over what it costs and what has run
// out behind it. A press opens the need under the head (need.ts), and a second one shuts it.
import { el, keyed, setText } from "../../ui/dom";
import type { View } from "../shell/screen";

class Chip {
  readonly node = el("li", "chip");
  private readonly key = el("button", "chip-open");
  private readonly word = el("span", "chip-word");
  private readonly cost = el("span", "chip-cost");
  private readonly out = el("span", "chip-out");

  constructor(press: () => void) {
    this.key.type = "button";
    this.key.addEventListener("click", press);
    this.key.append(this.word, " ", this.cost, " ", this.out);
    this.node.append(this.key);
  }

  draw(need: View["felt"][number], open: boolean): void {
    this.node.dataset["tone"] = need.tone;
    this.key.setAttribute("aria-expanded", String(open));
    setText(this.word, need.name);
    setText(this.cost, need.costs_now);
    setText(this.out, need.need_out?.text ?? "");
    this.out.hidden = !need.need_out;
  }
}

export class FeltRow {
  readonly node = el("ul", "felt");
  private chips = new Map<string, Chip>();

  constructor(private readonly press: (need: string) => void) {}

  /** `whole`: a scene has the goal alone. `open`: the need that is open. */
  draw(view: View, whole: boolean, open: string | null): void {
    this.node.hidden = !whole || view.felt.length === 0;
    this.chips = keyed(this.node, view.felt, (f) => f.need, this.chips, (f) => new Chip(() => { this.press(f.need); }));
    for (const f of view.felt) this.chips.get(f.need)!.draw(f, f.need === open);
  }
}
