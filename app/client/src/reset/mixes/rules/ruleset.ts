// What set_rules is sent after a change to a day's rules (SC75): the whole list, in order, with no name on anything.
import type { Wire } from "../../../api/reset";
import type { Action } from "../../shell/actions";

export type Rule = Wire["Day"]["rules"][number];
export type ShareRule = Extract<Rule["when"], { kind: "share" }>;
/** A rule on a store. Only a save from before shares has amounts. */
export type StoreRule = ShareRule | Extract<Rule["when"], { kind: "store" }>;
export const onStore = (when: Rule["when"]): when is StoreRule => when.kind === "share" || when.kind === "store";

/** Every way to the rules is shut until their tab opens. */
export const rulesOpen = (view: Wire["View"]): boolean => view.screens.some((s) => s.screen === "rules");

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
