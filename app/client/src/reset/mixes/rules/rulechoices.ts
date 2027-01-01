// What a rule of a day can wait on and can run, and the rule that each pick makes (SC75).
import type { Wire } from "../../../api/reset";
import { stoppedSaid } from "../says";
import { blockedLines } from "../../shell/refusal";
import { mayTake } from "../editor/offered";
import { offers } from "../shares";
import { realStores } from "../../shell/parts";
import { handsBusy } from "../../work/run";
import type { ScreenContext, View } from "../../shell/screen";
import type { Choice } from "../../shell/pick/picker";
import type { Group, Tile } from "./choose";
import { apart, capOf, firstMarks, fits } from "./level";
import { onStore, type Draft, type Rule, type Slot, type Waits } from "./ruleset";

export const waitId = (when: Rule["when"] | null | undefined): string =>
  when?.kind === "store" ? `store ${when.store}` : when?.kind === "need" ? `need ${when.need}` : when?.kind === "season" ? `season ${when.season_id}` : "";

export const useId = (rule: Draft): string => (rule.kind === "tap" ? `tap ${rule.card}` : rule.kind === "mix" ? `mix ${rule.mix}` : "");

/** The one the head's season card shows, the one it names next, and any that a rule already names, once each (SC75). */
export function seasons(view: View): Choice[] {
  const { season } = view;
  const card = season ? [{ id: season.season_id, text: season.name }, { id: season.next_id, text: season.next }] : [];
  const ruled = view.days.flatMap((d) => d.rules.flatMap((r) => [r.when, r.and_when].flatMap((w) => (w?.kind === "season" ? [{ id: w.season_id, text: w.name }] : []))));
  const found = new Map<string, string>();
  for (const { id, text } of [...card, ...ruled]) if (id && text && !found.has(id)) found.set(id, text);
  return [...found].map(([id, text]) => ({ id: `season ${id}`, text }));
}

/** A list with what the rule has already, where nothing offers that any more: its need, store or job may be gone. */
const withOwn = <C extends Choice>(choices: C[], own: Choice | null): (C | Choice)[] => (own && !choices.some((c) => c.id === own.id) ? [...choices, own] : choices);

/** `own`: what the rule whose list it is waits on there. */
export function waitGroups(ctx: ScreenContext, view: View, own: Rule["when"] | null = null): Group[] {
  const has = (kind: Waits["kind"]): Choice | null => (own?.kind === kind ? { id: waitId(own), text: own.name ?? "\u2014" } : null);
  return [
    { id: "needs", title: ctx.word("heading/rule_needs"), choices: withOwn(view.rule_needs.map((n) => ({ id: `need ${n.need}`, text: n.name })), has("need")) },
    { id: "seasons", title: ctx.word("heading/rule_seasons"), choices: seasons(view) },
    { id: "stores", title: ctx.word("heading/stores"), choices: withOwn(realStores(view).filter((s) => !s.find).map((s) => ({ id: `store ${s.store}`, text: s.name })), has("store")) },
  ].filter((g) => g.choices.length > 0);
}

/** What the second thing is picked from: nothing else first, and the same list without what the first has. */
export function andGroups(ctx: ScreenContext, view: View, when: Rule["when"] | null, own: Rule["and_when"]): Group[] {
  const taken = waitId(when);
  return [{ id: "none", title: "", choices: [{ id: "", text: ctx.word("rule_and_none") }] },
    ...waitGroups(ctx, view, own).map((g) => ({ ...g, choices: g.choices.filter((c) => c.id !== taken) }))];
}

export const canMake = (view: View): boolean => view.rule_needs.length > 0 || realStores(view).some((s) => !s.find);

/** Whether a rule on this day can name the job: on the player's what a tap starts, on anybody else's a standing job that they may do. */
const names = (view: View, day: Wire["Day"]) => (c: View["cards"][number]): boolean =>
  day.owner === view.days[0]!.owner ? c.queue_as !== null : c.mixable && c.rule_takes && mayTake(day, c);

/** The jobs that fit what a rule waits on: those that meet its need, or that make its store where it starts under a mark. */
function fitting(view: View, when: Rule["when"] | null | undefined): (card: View["cards"][number]) => boolean {
  if (when?.kind === "need") {
    const met = view.rule_needs.find((n) => n.need === when.need)?.met_by ?? [];
    return (card) => met.some((c) => c.id === card.card);
  }
  return onStore(when) && !when.over ? (card) => card.gives.some((g) => g.id === when.store) : () => false;
}

/** The jobs that meet the needs a rule waits on, in the order each need has them. */
const metBy = (view: View, ...waits: (Rule["when"] | null | undefined)[]): string[] =>
  waits.flatMap((w) => (w?.kind === "need" ? view.rule_needs.find((n) => n.need === w.need)?.met_by.map((c) => c.id) ?? [] : []));

/** Why it can't be done now. That nobody has the need it is for, that the hands are on other work or that its store is full is no reason
 *  here: the rule waits. */
function cant(ctx: ScreenContext, view: View, card: View["cards"][number]): { note?: string } {
  const note = card.blocked && !card.no_room && !handsBusy(view, card) ? blockedLines(ctx, { ...card.blocked, unfelt: null }).join(" ") : "";
  return note ? { note } : {};
}

/** Only a level or a need can have a job tapped for it. */
const tappable = (...waits: (Rule["when"] | null | undefined)[]): boolean => waits.some((w) => w?.kind === "store" || w?.kind === "need");

/** The jobs that fit either thing, those that fit both first, the mixes with a new one last, and the other jobs. */
export function useGroups(ctx: ScreenContext, view: View, day: Wire["Day"], rule: Draft): Group[] {
  const jobs = tappable(rule.when, rule.and_when) ? view.cards.filter(names(view, day)) : [];
  const either = [fitting(view, rule.when), fitting(view, rule.and_when)];
  const fits = (card: View["cards"][number]): number => either.filter((f) => f(card)).length;
  const tiles = (cards: View["cards"]): Tile[] => cards.map((c) => ({ id: `tap ${c.card}`, text: c.name, ...cant(ctx, view, c) }));
  const own = rule.kind === "tap" && !jobs.some((c) => c.card === rule.card)
    ? { id: useId(rule), text: rule.name ?? view.cards.find((c) => c.card === rule.card)?.name ?? "\u2014" } : null;
  const met = metBy(view, rule.when, rule.and_when);
  const fit = jobs.filter((c) => fits(c) > 0).sort((a, b) => fits(b) - fits(a) || met.indexOf(a.card) - met.indexOf(b.card));
  return [
    { id: "fit", title: fit.length > 0 ? ctx.word("heading/rule_fit") : "", choices: tiles(fit) },
    { id: "mixes", title: ctx.word("heading/rule_mixes"), choices: [...view.mixes.filter((m) => offers(view, day, m) || rule.kind === "mix" && rule.mix === m.mix).map((m) => ({ id: `mix ${m.mix}`, text: m.name, note: stoppedSaid(ctx, m) })), { id: "new", text: ctx.word("new_mix") }] },
    { id: "jobs", title: ctx.word("heading/rule_jobs"), choices: withOwn(tiles(jobs.filter((c) => fits(c) === 0)), own) },
  ];
}

export function picked(rule: Draft, value: string): Draft {
  const [kind, id] = value.split(" ") as ["mix" | "tap", string];
  const { when, and_when } = rule;
  return kind === "mix" ? { kind, when, and_when, mix: id } : { kind, when, and_when, card: id, name: null };
}

/** A store to wait on, with the marks of the one before where they can still be. */
function onThe(view: View, id: string, was: Rule["when"] | null | undefined): Waits {
  const cap = capOf(view, id);
  const over = onStore(was) && was.over;
  const next = { kind: "store" as const, store: id, over, name: view.stores.find((s) => s.store === id)?.name ?? null, ...(onStore(was) ? { comes_on: was.comes_on, lets_go: was.lets_go } : firstMarks(over, cap)) };
  const kept = fits(next, "comes_on", next.comes_on, cap) && fits(next, "lets_go", next.lets_go, cap) && (cap !== null || (next.comes_on.kind === "units" && next.lets_go.kind === "units"));
  return kept ? next : { ...next, ...firstMarks(over, cap) };
}

function waitOf(view: View, value: string, was: Rule["when"] | null | undefined): Waits {
  const [kind, id] = value.split(" ") as [string, string];
  if (kind === "need") return { kind: "need", need: id, name: view.rule_needs.find((n) => n.need === id)!.name };
  if (kind === "season") return { kind: "season", season_id: id, name: seasons(view).find((s) => s.id === value)!.text };
  return onThe(view, id, was);
}

const firstMix = (view: View, day: Wire["Day"]): string => view.mixes.find((m) => offers(view, day, m))?.mix ?? "";

/** A job that has nothing left to be tapped for gives way: a new rule's to nothing, a listed one's to a mix. */
function tapless(view: View, day: Wire["Day"], rule: Draft, draft: boolean): Draft {
  const { when, and_when } = rule;
  if (rule.kind === "mix" || tappable(when, and_when)) return rule;
  return draft ? { kind: null, when, and_when } : { kind: "mix", when, and_when, mix: firstMix(view, day) };
}

/** Whether the card is one that meets this need. */
const meets = (view: View, need: string, card: string): boolean => view.rule_needs.some((n) => n.need === need && n.met_by.some((c) => c.id === card));

/**
 * The rule waiting on something else. A new rule keeps only what the player picked, where it still can be. A rule that is there keeps
 * what it runs where it can, and takes a need's card, or else a mix, where it can't. A second thing that is now the first goes.
 */
export function waitsOn(view: View, day: Wire["Day"], rule: Draft, value: string, draft: boolean): Draft {
  const when = waitOf(view, value, rule.when);
  const and_when = rule.and_when && waitId(rule.and_when) !== value ? rule.and_when : null;
  const next = { ...rule, when, and_when };
  // only a job that was there to meet the one need it waited on gives way to this need's card
  if (when.kind !== "need" || and_when || rule.kind !== "tap" || rule.when?.kind !== "need" || meets(view, when.need, rule.card) || !meets(view, rule.when.need, rule.card)) {
    return tapless(view, day, next, draft);
  }
  if (draft) return { kind: null, when, and_when };
  const can = view.cards.filter(names(view, day));
  const met = view.rule_needs.find((n) => n.need === when.need)!.met_by.find((m) => can.some((c) => c.card === m.id));
  return met ? { kind: "tap", when, and_when, card: met.id, name: met.name } : { kind: "mix", when, and_when, mix: firstMix(view, day) };
}

/** The rule with this second thing, or with nothing else. */
export function andOn(view: View, day: Wire["Day"], rule: Draft, value: string, draft: boolean): Draft {
  return tapless(view, day, { ...rule, and_when: value === "" ? null : waitOf(view, value, rule.and_when) }, draft);
}

/** In a rule that waits on two things, each store's "until" that the player never set stands close to its start mark. */
export function close(view: View, rule: Draft, set: (slot: Slot) => boolean): Draft {
  if (!rule.and_when) return rule;
  const near = <W extends Rule["when"]>(slot: Slot, w: W): W => (onStore(w) && !set(slot) ? apart(w, capOf(view, w.store)) as W : w);
  return { ...rule, when: rule.when && near("when", rule.when), and_when: near("and_when", rule.and_when) };
}
