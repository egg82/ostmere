// What set_rules is sent after a change to a day's rules (SC75): the whole list, in order, with no name on anything.
import type { Wire } from "../../../api/reset";
import type { Action } from "../../shell/actions";

export type Rule = Wire["Day"]["rules"][number];
export type StoreRule = Extract<Rule["when"], { kind: "store" }>;

/** Every way to the rules is shut until their tab opens. */
export const rulesOpen = (view: Wire["View"]): boolean => view.screens.some((s) => s.screen === "rules");

export const UNITS_PER_ITEM = 3_600_000;

/** A level as typed, in engine units. Null: it isn't a number of items. */
export function units(typed: string): number | null {
  const s = typed.trim().replace(",", ".");
  return /^\d+(\.\d+)?$/.test(s) ? Math.round(Number(s) * UNITS_PER_ITEM) : null;
}

/** The server takes no rule with a name in it (api/game/requests.py, SetRules). */
const unnamed = (rule: Rule): Rule => {
  const when = rule.when.kind === "otherwise" ? rule.when : { ...rule.when, name: null };
  return rule.kind === "tap" ? { ...rule, when, name: null } : { ...rule, when };
};

export const setRules = (owner: string, rules: readonly Rule[]): Action => ({ kind: "set_rules", owner, rules: rules.map(unnamed) });

/** The list with the rule at `at` one place up or down, or null at an end. */
export function moved(rules: readonly Rule[], at: number, by: -1 | 1): Rule[] | null {
  const to = at + by;
  if (to < 0 || to >= rules.length) return null;
  const next = [...rules];
  [next[at], next[to]] = [next[to]!, next[at]!];
  return next;
}

/** A store's rule with one of its two levels set. Where it lets go is never on the wrong side of where it starts: the other follows. */
export function leveled(when: StoreRule, which: "level_units" | "until_units", to: number): StoreRule {
  const next = { ...when, [which]: to };
  const crossed = when.over ? next.until_units > next.level_units : next.until_units < next.level_units;
  return crossed ? { ...next, level_units: to, until_units: to } : next;
}
