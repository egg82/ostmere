// What set_rules is sent after a change to a day's rules (SC75): the whole list, in order, with no name on anything.
import type { Wire } from "../../../api/reset";
import type { Action } from "../../shell/actions";

export type Rule = Wire["Day"]["rules"][number];
/** A rule on a store. Each of its two marks is an amount or a share. */
export type StoreRule = Extract<Rule["when"], { kind: "store" }>;
export type Mark = StoreRule["comes_on"];
/** What a rule waits on, its first thing or its second. */
export type Waits = NonNullable<Rule["and_when"]>;
export type Slot = "when" | "and_when";
/** A rule as it is being made: what it waits on and what it runs are each null until the player picks it. A rule is one, with both. */
export type Draft = ({ kind: "mix"; mix: string } | { kind: "tap"; card: string; name: string | null } | { kind: null }) & { when: Rule["when"] | null; and_when: Rule["and_when"] };
export const isRule = (draft: Draft): draft is Rule => draft.kind !== null && draft.when !== null;
export const onStore = (when: Rule["when"] | null | undefined): when is StoreRule => when?.kind === "store";

/** Every way to the rules is shut until their tab opens. */
export const rulesOpen = (view: Wire["View"]): boolean => view.screens.some((s) => s.screen === "rules");

/** The server takes no rule with a name in it (api/game/requests.py, SetRules). */
const unnamed = (rule: Rule): Rule => {
  const when = rule.when.kind === "otherwise" ? rule.when : { ...rule.when, name: null };
  const and_when = rule.and_when && { ...rule.and_when, name: null };
  return rule.kind === "tap" ? { ...rule, when, and_when, name: null } : { ...rule, when, and_when };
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
