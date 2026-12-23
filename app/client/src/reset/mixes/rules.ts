// The day's rules, first to last (SC75): when each holds, what it sets or taps, and whether it is passed over.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import { itemsNeeded } from "../shell/amounts";
import type { ScreenContext, View } from "../shell/screen";

type Rule = Wire["Day"]["rules"][number];

function lineOf(ctx: ScreenContext, when: Rule["when"], mix: string): string {
  if (when.kind === "otherwise") return ctx.word("rule_else", { mix });
  if (when.kind === "season") return ctx.word("rule_season", { season: "\u2014", mix });   // the wire gives a season no name
  return ctx.word(when.over ? "rule_over" : "rule_under", { store: when.name ?? "", n: itemsNeeded(when.level_units), m: itemsNeeded(when.until_units), mix });
}

export function ruleList(ctx: ScreenContext): { node: HTMLElement; draw(view: View, day: Wire["Day"]): void } {
  const node = el("details", "mix-rules");
  const list = el("ol", "rule-list");
  const title = el("summary", "rule-title");
  node.append(title, list);
  return {
    node,
    draw: (view, day) => {
      node.hidden = day.rules.length === 0;
      if (node.hidden) return;
      title.textContent = ctx.word("rules");
      list.replaceChildren(...day.rules.map((rule, at) => {
        const row = el("li", "rule-row");
        const sets = rule.kind === "tap" ? rule.name ?? "" : view.mixes.find((m) => m.mix === rule.mix)?.name ?? "";
        row.append(el("span", "rule-line", lineOf(ctx, rule.when, sets)));
        if (day.passed.includes(at)) row.append(el("span", "rule-passed", ctx.word("rule_passed", { mix: sets })));
        return row;
      }));
    },
  };
}
