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

/** `under`: how many of the rules stand under Next. Null: it isn't said, and a server of the image before this one takes no list that says it. */
export const setRules = (owner: string, rules: readonly Rule[], under: number | null = null): Action =>
  ({ kind: "set_rules", owner, rules: rules.map(unnamed), ...(under === null ? {} : { under_next: under }) }) as Action;

/** Where the rules end: otherwise stays last. */
export function endOf(rules: readonly { when: Draft["when"] }[]): number {
  const other = rules.findIndex((r) => r.when?.kind === "otherwise");
  return other < 0 ? rules.length : other;
}
/** The place among the day's rules that Next's row stands before, which is otherwise's on a day without the row. */
export const nextAt = ({ rules, under_next }: Pick<Wire["Day"], "rules" | "under_next">): number => Math.max(0, endOf(rules) - (under_next ?? 0));
/** The rule at that place stands under Next. */
export const isUnder = (day: Wire["Day"], n: number): boolean => n >= nextAt(day) && n < endOf(day.rules);

/** The list with what is at `from` put at `to`. */
export function moved<T>(rows: readonly T[], from: number, to: number): T[] {
  const next = [...rows];
  next.splice(to, 0, ...next.splice(from, 1));
  return next;
}
