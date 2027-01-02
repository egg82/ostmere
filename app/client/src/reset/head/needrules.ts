// The rules of one day that wait on an opened need (SC83), as the Rules page has them at rest, and "New rule", which opens that day's list filled in.
import type { Wire } from "../../api/reset";
import { el, keyed, setText, tapFeedback } from "../../ui/dom";
import { restLine, type Rest } from "../mixes/rules/rest";
import { shownOf } from "../mixes/rules/shown";
import type { ScreenContext, View } from "../shell/screen";
import { opens } from "../sound/press";

interface RuleLine { node: HTMLLIElement; rest: Rest }

export class NeedRules {
  private readonly rules = el("ol", "rule-list");
  private readonly make = el("button", "quiet-button need-new");
  readonly nodes = [this.rules, this.make];
  private lines = new Map<string, RuleLine>();
  private filled: View["felt"][number]["new_rule"] = null;
  private owner = "";

  constructor(private readonly ctx: ScreenContext) {
    this.make.type = "button";
    opens(this.make);
    this.make.addEventListener("click", () => {
      tapFeedback();
      if (this.filled) ctx.goTo({ page: "rules", id: this.owner, filled: this.filled });
    });
  }

  /** `at`: the places of the rules in the day's. */
  draw(view: View, day: Wire["Day"] | undefined, at: number[], filled: View["felt"][number]["new_rule"]): void {
    this.owner = day?.owner ?? "";
    this.filled = filled;
    this.lines = keyed(this.rules, at, String, this.lines, (n) => this.ruleLine(n));
    for (const n of at) {
      const { node, rest } = this.lines.get(String(n))!;
      const shown = shownOf(this.ctx, { view, day: day! }, { rule: day!.rules[n]!, id: n, n, number: String(n + 1) }, null, () => false);
      node.classList.toggle("on", shown.on);
      node.classList.toggle("passed", shown.passed);
      rest.draw(shown);
    }
    this.make.hidden = !filled;
    if (filled) setText(this.make, this.ctx.word("new_rule"));
  }

  /** A row leads to its rule on Rules, and a mix's name to the mix. */
  private ruleLine(n: number): RuleLine {
    const node = el("li", "rule-row");
    const rest = restLine(this.ctx, {
      toggle: () => { this.ctx.goTo({ page: "rules", id: this.owner, rule: n }); },
      openMix: (mix) => { this.ctx.goTo({ page: "day", id: this.owner, mix }); },
    }, () => now!);
    let now: Parameters<Rest["draw"]>[0] | null = null;
    rest.tap.removeAttribute("aria-expanded");
    node.append(rest.node);
    return { node, rest: { ...rest, draw: (shown) => { now = shown; rest.draw(shown); } } };
  }
}
