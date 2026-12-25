// What each row of the list is shown (SC75): the rows in order, and what each says and why it is or isn't on.
import type { Wire } from "../../../api/reset";
import { heldAt, itemsHeld } from "../../shell/amounts";
import type { ScreenContext, View } from "../../shell/screen";
import { percent } from "../facts";
import { capOf, markText, valueOf } from "./level";
import type { RuleShown } from "./row";
import { useGroups, useId, waitGroups, waitId } from "./rulechoices";
import { onStore, type Rule, type StoreRule } from "./ruleset";

/** The row of a rule that isn't in the list yet, and of the mix for otherwise where no rule says it. */
export const DRAFT = -1;
export const FALLBACK = -2;

export interface Shown { view: View; day: Wire["Day"] }
export interface Entry { rule: Rule; id: number; n: number; number: string }

/** Why it is or isn't on. */
function reason(ctx: ScreenContext, { view, day }: Shown, rule: Rule, n: number): string {
  if (day.rule_on === n) return ctx.word("rule_on");
  if (day.passed.includes(n)) return ctx.word("rule_passed");
  if (day.holding.includes(n)) return day.rule_on !== null && day.rule_on < n ? ctx.word("rule_behind", { n: String(day.rule_on + 1) }) : "";
  const { when } = rule;
  if (!onStore(when)) return "";
  const held = heldIn(ctx, view, when.store);
  if (held === null) return "";
  const cap = capOf(view, when.store);
  return ctx.word("rule_now", { n: when.comes_on.kind === "share" && cap !== null ? `${percent(Math.round((held / cap) * 100) * 100)}%` : itemsHeld(held) });
}

function heldIn(ctx: ScreenContext, view: View, store: string): number | null {
  const at = view.stores.find((s) => s.store === store)?.now;
  return at ? heldAt(at, ctx.now()) : null;
}

export function shownOf(ctx: ScreenContext, seen: Shown, { rule, id, n, number }: Entry, open: number | null): RuleShown {
  const { view, day } = seen, { when } = rule;
  const store = onStore(when) ? when.store : "";
  const cap = onStore(when) ? capOf(view, store) : null;
  const held = onStore(when) ? heldIn(ctx, view, store) : null;
  const marks = (on: StoreRule): string => ctx.word(on.over ? "rule_over" : "rule_under", { n: markText(on.comes_on.kind, valueOf(on.comes_on)), m: markText(on.lets_go.kind, valueOf(on.lets_go)) });
  return {
    rule, number, cap, marks,
    waits: when.kind === "otherwise" ? ctx.word("rule_else") : when.name ?? view.stores.find((s) => s.store === store)?.name ?? view.rule_needs.find((r) => when.kind === "need" && r.need === when.need)?.name ?? "\u2014",
    runs: rule.kind === "tap" ? rule.name ?? view.cards.find((c) => c.card === rule.card)?.name ?? "" : view.mixes.find((m) => m.mix === rule.mix)?.name ?? "",
    why: id === DRAFT ? "" : id === FALLBACK ? (day.rule_on === null ? ctx.word("rule_on") : "") : reason(ctx, seen, rule, n),
    on: id === FALLBACK ? day.rule_on === null : n >= 0 && day.rule_on === n,
    passed: day.passed.includes(n),
    open: open === id,
    draft: id === DRAFT,
    fixed: id === FALLBACK,
    first: n <= 0,
    last: n === day.rules.length - 1,
    when: { groups: waitGroups(ctx, view), value: waitId(when) },
    use: { groups: useGroups(ctx, view, day, when), value: useId(rule) },
    held: held === null ? "" : cap === null ? ctx.word("rule_now", { n: itemsHeld(held) }) : ctx.word("rule_now_of", { n: itemsHeld(held), cap: itemsHeld(cap) }),
  };
}

/** The list's rows in order: the rules, the new one before otherwise, and otherwise's mix where no rule says it. */
export function entries(seen: Shown, draft: Rule | null, idAt: (n: number) => number): Entry[] {
  const { rules, active } = seen.day;
  const out = rules.map((rule, n) => ({ rule, id: idAt(n), n }));
  const other = rules.findIndex((r) => r.when.kind === "otherwise");
  if (draft) out.splice(other < 0 ? out.length : other, 0, { rule: draft, id: DRAFT, n: DRAFT });
  if (other < 0 && active !== null) out.push({ rule: { kind: "mix", when: { kind: "otherwise" }, mix: active }, id: FALLBACK, n: FALLBACK });
  return out.map((e, at) => ({ ...e, number: e.rule.when.kind === "otherwise" ? "" : String(at + 1) }));
}
