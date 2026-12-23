// The day's rules, first to last (SC75): when each holds, what it sets or taps, whether it is passed over, and the changes to the list.
import type { Wire } from "../../../api/reset";
import { el, keyed } from "../../../ui/dom";
import { itemsNeeded } from "../../shell/amounts";
import type { ScreenContext, View } from "../../shell/screen";
import { Doing } from "../../work/doing";
import { canMake, newRule } from "./rulenew";
import { ruleRow, type RuleRow } from "./rulerow";
import { setRules, type Rule } from "./ruleset";

function lineOf(ctx: ScreenContext, when: Rule["when"], mix: string): string {
  if (when.kind === "otherwise") return ctx.word("rule_else", { mix });
  if (when.kind === "season") return ctx.word("rule_season", { season: when.name ?? "\u2014", mix });
  return ctx.word(when.over ? "rule_over" : "rule_under", { store: when.name ?? "", n: itemsNeeded(when.level_units), m: itemsNeeded(when.until_units), mix });
}

/** What each rule is about, whatever its levels, with a count where two are about the same: a row lives through its own changes. */
function keysOf(rules: readonly Rule[]): string[] {
  const seen = new Map<string, number>();
  return rules.map((r) => {
    const on = r.when.kind === "store" ? `${r.when.store} ${r.when.over}` : r.when.kind === "season" ? r.when.season_id : "";
    const what = `${r.kind === "tap" ? r.card : r.mix} ${r.when.kind} ${on}`;
    const n = (seen.get(what) ?? 0) + 1;
    seen.set(what, n);
    return `${what} ${n}`;
  });
}

export function ruleList(ctx: ScreenContext): { node: HTMLElement; draw(view: View, day: Wire["Day"]): void } {
  const node = el("details", "mix-rules");
  const list = el("ol", "rule-list");
  const title = el("summary", "rule-title");
  const doing = new Doing(ctx, () => { list.setAttribute("aria-busy", String(doing.busy)); });
  let rows = new Map<string, RuleRow>();
  let owner = "";
  const send = (rules: Rule[]): void => { void doing.ask(setRules(owner, rules)); };
  const make = newRule(ctx, send);
  node.append(title, list, make.node, doing.said);
  return {
    node,
    draw: (view, day) => {
      doing.draw(view);
      if (owner !== day.owner) { doing.forget(); make.close(); }
      owner = day.owner;
      node.hidden = day.rules.length === 0 && !canMake(view, day);
      if (node.hidden) return;
      title.textContent = ctx.word("rules");
      make.draw(view, day);
      const held = list.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
      const keys = keysOf(day.rules);
      rows = keyed(list, day.rules.map((rule, at) => ({ rule, at })), ({ at }) => `${owner} ${keys[at]!}`, rows, () => ruleRow(ctx, send));
      day.rules.forEach((rule, at) => {
        const sets = rule.kind === "tap" ? rule.name ?? "" : view.mixes.find((m) => m.mix === rule.mix)?.name ?? "";
        rows.get(`${owner} ${keys[at]!}`)!.draw({
          rules: day.rules, at, line: lineOf(ctx, rule.when, sets), passed: day.passed.includes(at) ? ctx.word("rule_passed", { mix: sets }) : null,
        });
      });
      if (held?.isConnected && document.activeElement !== held) held.focus({ preventScroll: true });
    },
  };
}
