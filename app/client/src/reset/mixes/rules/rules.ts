// The day's rules, first to last (SC75): when each holds, what it sets or taps, which is on, whether it is passed over, and the changes to the list.
import type { Wire } from "../../../api/reset";
import { el, keyed } from "../../../ui/dom";
import type { ScreenContext, View } from "../../shell/screen";
import { Doing } from "../../work/doing";
import { itemsSet } from "../../shell/amounts";
import { percent } from "../facts";
import { capOf, sharesOf, type Pair } from "./level";
import { canMake, newRule } from "./rulenew";
import { ruleRow, SLOTS, type RuleRow } from "./rulerow";
import { onStore, setRules, type Mark, type Rule, type StoreRule } from "./ruleset";

function lineOf(ctx: ScreenContext, when: Rule["when"], { n, m, mix }: typeof SLOTS): string {
  if (when.kind === "otherwise") return ctx.word("rule_else", { mix });
  if (when.kind === "season") return ctx.word("rule_season", { season: when.name ?? "\u2014", mix });
  if (when.kind === "need") return ctx.word("rule_need", { need: when.name ?? "\u2014", mix });
  return ctx.word(when.over ? "rule_over" : "rule_under", { store: when.name ?? "", n, m, mix });
}

/** A rule's marks as they are, where there is no limit to read an amount against. */
const inItems = (shape: string, when: StoreRule): string => {
  const set = (mark: Mark): string => (mark.kind === "units" ? itemsSet(mark.units) : `${percent(mark.share)}%`);
  return shape.replace(/\u0001%?/, () => set(when.at)).replace(/\u0002%?/, () => set(when.until));
};

/** The sentence as it is heard. */
const said = (shape: string, levels: Pair | null, mix: string): string =>
  shape.replace(SLOTS.n, () => percent(levels?.share ?? 0)).replace(SLOTS.m, () => percent(levels?.until_share ?? 0)).replace(SLOTS.mix, () => mix);

/** What each rule is about, whatever its levels, with a count where two are about the same: a row lives through its own changes. */
function keysOf(rules: readonly Rule[]): string[] {
  const seen = new Map<string, number>();
  return rules.map((r) => {
    const on = onStore(r.when) ? `store ${r.when.store} ${r.when.over}` : r.when.kind === "season" ? `season ${r.when.season_id}` : r.when.kind === "need" ? `need ${r.when.need}` : r.when.kind;
    const what = `${r.kind === "tap" ? r.card : r.mix} ${on}`;
    const n = (seen.get(what) ?? 0) + 1;
    seen.set(what, n);
    return `${what} ${n}`;
  });
}

export function ruleList(ctx: ScreenContext, open: (owner: string, mix: string, made?: (mix: string) => void) => void): { node: HTMLElement; draw(view: View, day: Wire["Day"]): void } {
  const node = el("section", "mix-rules");
  const list = el("ol", "rule-list");
  const doing = new Doing(ctx, () => { list.setAttribute("aria-busy", String(doing.busy)); });
  let rows = new Map<string, RuleRow>();
  let owner = "";
  /** `focus` is the place in the new list the keyboard goes to, to that rule's handle if `onHandle`; past its end, to "New rule". */
  const send = (rules: Rule[], focus?: number, onHandle?: boolean): Promise<void> => {
    const asked = owner;
    return doing.ask(setRules(asked, rules)).then((got) => {
      if (got !== "done" || focus === undefined || owner !== asked) return;
      const row = list.children[focus] as HTMLElement | undefined;
      if (row) (onHandle ? row.querySelector<HTMLElement>(".rule-handle")! : row).focus();
      else make.focus();
    });
  };
  const make = newRule(ctx, (rules, focus) => { void send(rules, focus); }, (of, made) => { open(of, "", made); });
  node.append(list, make.node, doing.said);
  return {
    node,
    draw: (view, day) => {
      doing.draw(view);
      if (owner !== day.owner) { doing.forget(); make.close(); }
      owner = day.owner;
      make.node.hidden = !canMake(view);
      if (!make.node.hidden) make.draw(view, day);
      const held = list.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
      const keys = keysOf(day.rules);
      const before = rows;
      rows = keyed(list, day.rules.map((rule, at) => ({ rule, at })), ({ at }) => `${owner} ${keys[at]!}`, rows, ({ rule }) => ruleRow(ctx, { send, busy: () => doing.busy }, rule.kind === "mix" ? (mix) => { open(owner, mix); } : null));
      for (const [key, row] of before) if (rows.get(key) !== row) row.shut();
      day.rules.forEach((rule, at) => {
        const sets = rule.kind === "tap" ? rule.name ?? "" : view.mixes.find((m) => m.mix === rule.mix)?.name ?? "";
        const { when } = rule;
        const cap = onStore(when) ? capOf(view, when.store) : null;
        const levels = onStore(when) ? sharesOf(when, cap) : null;
        const shape = onStore(when) && !levels ? inItems(lineOf(ctx, when, SLOTS), when) : lineOf(ctx, when, SLOTS);
        rows.get(`${owner} ${keys[at]!}`)!.draw({
          rules: day.rules, at, line: said(shape, levels, sets), shape, mix: sets, cap, passed: day.passed.includes(at) ? ctx.word("rule_passed", { mix: sets }) : null, on: day.rule_on === at,
        });
      });
      if (held?.isConnected && document.activeElement !== held) held.focus({ preventScroll: true });
    },
  };
}
