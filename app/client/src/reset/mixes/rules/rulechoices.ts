// What a rule of a day can wait on and can run, and the rule that each pick makes (SC75).
import type { Wire } from "../../../api/reset";
import { realStores } from "../../shell/parts";
import type { ScreenContext, View } from "../../shell/screen";
import type { Choice } from "../../shell/pick/picker";
import type { Group } from "./choose";
import { capOf, firstMarks, fits } from "./level";
import { onStore, type Draft, type Rule } from "./ruleset";

export const waitId = (when: Rule["when"] | null): string =>
  when?.kind === "store" ? `store ${when.store}` : when?.kind === "need" ? `need ${when.need}` : when?.kind === "season" ? `season ${when.season_id}` : "";

export const useId = (rule: Draft): string => (rule.kind === "tap" ? `tap ${rule.card}` : rule.kind === "mix" ? `mix ${rule.mix}` : "");

/** The one the head's season card shows, the one it names next, and any that a rule already names, once each (SC75). */
export function seasons(view: View): Choice[] {
  const { season } = view;
  const card = season ? [{ id: season.season_id, text: season.name }, { id: season.next_id, text: season.next }] : [];
  const ruled = view.days.flatMap((d) => d.rules.flatMap((r) => (r.when.kind === "season" ? [{ id: r.when.season_id, text: r.when.name }] : [])));
  const found = new Map<string, string>();
  for (const { id, text } of [...card, ...ruled]) if (id && text && !found.has(id)) found.set(id, text);
  return [...found].map(([id, text]) => ({ id: `season ${id}`, text }));
}

export function waitGroups(ctx: ScreenContext, view: View): Group[] {
  return [
    { id: "needs", title: ctx.word("heading/rule_needs"), choices: view.rule_needs.map((n) => ({ id: `need ${n.need}`, text: n.name })) },
    { id: "seasons", title: ctx.word("heading/rule_seasons"), choices: seasons(view) },
    { id: "stores", title: ctx.word("heading/stores"), choices: realStores(view).map((s) => ({ id: `store ${s.store}`, text: s.name })) },
  ].filter((g) => g.choices.length > 0);
}

export const canMake = (view: View): boolean => view.rule_needs.length > 0 || realStores(view).length > 0;

const taps = (view: View, day: Wire["Day"]): boolean => day.owner === view.days[0]!.owner;

/** The jobs that fit what a rule waits on: those that meet its need, or that make its store where it starts under a mark. */
function fitting(view: View, when: Rule["when"] | null): (card: View["cards"][number]) => boolean {
  if (when?.kind === "need") {
    const met = view.rule_needs.find((n) => n.need === when.need)?.met_by ?? [];
    return (card) => met.some((c) => c.id === card.card);
  }
  return onStore(when) && !when.over ? (card) => card.gives.includes(when.store) : () => false;
}

/** The jobs that fit, the mixes with a new one last, and the other jobs. Only a level or a need can tap a job, and only on the player's own day. */
export function useGroups(ctx: ScreenContext, view: View, day: Wire["Day"], when: Rule["when"] | null): Group[] {
  const jobs = (when?.kind === "store" || when?.kind === "need") && taps(view, day) ? view.cards.filter((c) => c.queue_as !== null) : [];
  const fits = fitting(view, when);
  const tiles = (cards: View["cards"]): Choice[] => cards.map((c) => ({ id: `tap ${c.card}`, text: c.name }));
  const fit = jobs.filter(fits);
  return [
    { id: "fit", title: fit.length > 0 ? ctx.word("heading/rule_fit") : "", choices: tiles(fit) },
    { id: "mixes", title: ctx.word("heading/rule_mixes"), choices: [...view.mixes.map((m) => ({ id: `mix ${m.mix}`, text: m.name })), { id: "new", text: ctx.word("new_mix") }] },
    { id: "jobs", title: ctx.word("heading/rule_jobs"), choices: tiles(jobs.filter((c) => !fits(c))) },
  ];
}

export function picked(rule: Draft, value: string): Draft {
  const [kind, id] = value.split(" ") as ["mix" | "tap", string];
  return kind === "mix" ? { kind, when: rule.when, mix: id } : { kind, when: rule.when, card: id, name: null };
}

/** Whether the card is one that meets this need. */
const meets = (view: View, need: string, card: string): boolean => view.rule_needs.some((n) => n.need === need && n.met_by.some((c) => c.id === card));

/**
 * The rule waiting on something else. A new rule keeps only what the player picked, where it still can be. A rule that is there keeps
 * what it runs where it can, and takes a need's card, or else a mix, where it can't.
 */
export function waitsOn(view: View, day: Wire["Day"], rule: Draft, value: string, draft: boolean): Draft {
  const [kind, id] = value.split(" ") as [string, string];
  const anyMix = view.mixes[0]?.mix ?? "";
  if (kind === "need") {
    const need = view.rule_needs.find((n) => n.need === id)!;
    const when: Rule["when"] = { kind: "need", need: id, name: need.name };
    if (rule.kind === "tap" && meets(view, id, rule.card)) return { ...rule, when };
    // only a job that was there to meet another need gives way: of a new rule's to nothing, of a listed one's to this need's card
    if (rule.kind !== "tap" || rule.when?.kind !== "need" || !meets(view, rule.when.need, rule.card)) return { ...rule, when };
    if (draft) return { kind: null, when };
    const met = taps(view, day) ? need.met_by[0] : undefined;
    return met ? { kind: "tap", when, card: met.id, name: met.name } : { kind: "mix", when, mix: anyMix };
  }
  if (kind === "season") {
    const when: Rule["when"] = { kind: "season", season_id: id, name: seasons(view).find((s) => s.id === value)!.text };
    if (rule.kind === "mix") return { ...rule, when };
    return draft ? { kind: null, when } : { kind: "mix", when, mix: anyMix };
  }
  const cap = capOf(view, id), was = rule.when;
  const over = onStore(was) && was.over;
  const next = { kind: "store" as const, store: id, over, name: view.stores.find((s) => s.store === id)?.name ?? null, ...(onStore(was) ? { comes_on: was.comes_on, lets_go: was.lets_go } : firstMarks(over, cap)) };
  const kept = fits(next, "comes_on", next.comes_on, cap) && fits(next, "lets_go", next.lets_go, cap) && (cap !== null || (next.comes_on.kind === "units" && next.lets_go.kind === "units"));
  return { ...rule, when: kept ? next : { ...next, ...firstMarks(over, cap) } };
}
