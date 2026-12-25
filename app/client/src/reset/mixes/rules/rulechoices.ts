// What a rule of a day can wait on and can run, and the rule that each pick makes (SC75).
import type { Wire } from "../../../api/reset";
import { realStores } from "../../shell/parts";
import type { ScreenContext, View } from "../../shell/screen";
import type { Choice } from "../../shell/pick/picker";
import type { Group } from "./choose";
import { capOf, firstMarks, fits } from "./level";
import { onStore, type Rule } from "./ruleset";

export const waitId = (when: Rule["when"]): string =>
  when.kind === "store" ? `store ${when.store}` : when.kind === "need" ? `need ${when.need}` : when.kind === "season" ? `season ${when.season_id}` : "";

export const useId = (rule: Rule): string => (rule.kind === "tap" ? `tap ${rule.card}` : rule.mix === "" ? "" : `mix ${rule.mix}`);

/** The one the head's season card shows, the one it names next, and any that a rule already names, once each (SC75). */
export function seasons(view: View): Choice[] {
  const { season } = view;
  const card = season ? [{ id: season.season_id, text: season.name }, { id: season.next_id, text: season.next }] : [];
  const ruled = view.days.flatMap((d) => d.rules.flatMap((r) => (r.when.kind === "season" ? [{ id: r.when.season_id, text: r.when.name }] : [])));
  const found = new Map<string, string>();
  for (const { id, text } of [...card, ...ruled]) if (id && text && !found.has(id)) found.set(id, text);
  return [...found].map(([id, text]) => ({ id: `season ${id}`, text }));
}

/** What a new rule starts on: a need or a store, and a season only where there is neither. */
export const firstWait = (groups: readonly Group[]): Choice | undefined => (groups.find((g) => g.id !== "seasons") ?? groups[0])?.choices[0];

export function waitGroups(ctx: ScreenContext, view: View): Group[] {
  return [
    { id: "needs", title: ctx.word("heading/rule_needs"), choices: view.rule_needs.map((n) => ({ id: `need ${n.need}`, text: n.name })) },
    { id: "seasons", title: ctx.word("heading/rule_seasons"), choices: seasons(view) },
    { id: "stores", title: ctx.word("heading/stores"), choices: realStores(view).map((s) => ({ id: `store ${s.store}`, text: s.name })) },
  ].filter((g) => g.choices.length > 0);
}

export const canMake = (view: View): boolean => view.rule_needs.length > 0 || realStores(view).length > 0;

const taps = (view: View, day: Wire["Day"]): boolean => day.owner === view.days[0]!.owner;

/** The mixes, a new one last, and the jobs, which only a level or a need can tap, and only on the player's own day. */
export function useGroups(ctx: ScreenContext, view: View, day: Wire["Day"], when: Rule["when"]): Group[] {
  const jobs = (when.kind === "store" || when.kind === "need") && taps(view, day) ? view.cards.filter((c) => c.queue_as !== null) : [];
  return [
    { id: "mixes", title: ctx.word("heading/rule_mixes"), choices: [...view.mixes.map((m) => ({ id: `mix ${m.mix}`, text: m.name })), { id: "new", text: ctx.word("new_mix") }] },
    { id: "jobs", title: ctx.word("heading/rule_jobs"), choices: jobs.map((c) => ({ id: `tap ${c.card}`, text: c.name })) },
  ];
}

export function picked(rule: Rule, value: string): Rule {
  const [kind, id] = value.split(" ") as ["mix" | "tap", string];
  return kind === "mix" ? { kind, when: rule.when, mix: id } : { kind, when: rule.when, card: id, name: null };
}

/** The rule waiting on something else. A need's card comes picked on the player's day, and a new rule on a need with none waits for a choice. */
export function waitsOn(view: View, day: Wire["Day"], rule: Rule, value: string, draft: boolean): Rule {
  const [kind, id] = value.split(" ") as [string, string];
  const anyMix = view.mixes[0]?.mix ?? "";
  if (kind === "need") {
    const need = view.rule_needs.find((n) => n.need === id)!;
    const when: Rule["when"] = { kind: "need", need: id, name: need.name };
    const met = taps(view, day) ? need.met_by[0] : undefined;
    if (rule.kind === "tap" && need.met_by.some((c) => c.id === rule.card)) return { ...rule, when };
    if (!draft && rule.kind === "mix") return { ...rule, when };
    return met ? { kind: "tap", when, card: met.id, name: met.name } : { kind: "mix", when, mix: draft ? "" : anyMix };
  }
  if (kind === "season") {
    const when: Rule["when"] = { kind: "season", season_id: id, name: seasons(view).find((s) => s.id === value)!.text };
    return { kind: "mix", when, mix: (rule.kind === "mix" && rule.mix) || anyMix };
  }
  const cap = capOf(view, id), was = rule.when;
  const over = onStore(was) && was.over;
  const next = { kind: "store" as const, store: id, over, name: view.stores.find((s) => s.store === id)?.name ?? null, ...(onStore(was) ? { comes_on: was.comes_on, lets_go: was.lets_go } : firstMarks(over, cap)) };
  const kept = fits(next, "comes_on", next.comes_on, cap) && fits(next, "lets_go", next.lets_go, cap) && (cap !== null || (next.comes_on.kind === "units" && next.lets_go.kind === "units"));
  const when = kept ? next : { ...next, ...firstMarks(over, cap) };
  // a new rule that had nothing to run, or a need's own card, starts again with a mix
  return draft && (rule.kind === "tap" || rule.mix === "") ? { kind: "mix", when, mix: anyMix } : { ...rule, when };
}
