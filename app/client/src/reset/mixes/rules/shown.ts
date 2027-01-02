// What each row of the list is shown (SC75): the rows in order, and what each says and why it is or isn't on.
import type { Wire } from "../../../api/reset";
import { afterRound, ruleAhead, waitingIn } from "../../queue/entries";
import { stoppedSaid } from "../says";
import { heldAt, itemsHeld, itemsStored, small } from "../../shell/amounts";
import { partOpen } from "../../shell/parts";
import type { ScreenContext, View } from "../../shell/screen";
import { hoursOn, shortBy } from "../../work/facts";
import { emptied, noMixOn, percent } from "../facts";
import { townMixOf } from "../shares";
import { afterJob, jobInHand } from "../list/list";
import { capOf, goesAt, ruleMarks, untouched } from "./level";
import type { RuleShown, Thing } from "./row";
import { andGroups, useGroups, useId, waitGroups, waitId } from "./rulechoices";
import { endOf, isUnder, nextAt, onStore, type Draft, type Rule, type Slot, type StoreRule } from "./ruleset";
import { dayHurt } from "../../party/hurt";

/** The row of a rule that isn't in the list yet, and of otherwise where no rule says it: its mix, or the way to a first one. */
export const DRAFT = -1;
export const FALLBACK = -2;
/** The row for jobs with one place (order.ts). */
export const ORDER = -3;
/** Next's row (next.ts). */
export const NEXT = -4;

export interface Shown { view: View; day: Wire["Day"] }
export interface Entry { rule: Draft; id: number; n: number; number: string }

/** A rule takes over from a run at once, so nothing comes "after" one. */
const onRun = ({ queued, queued_on }: View): boolean => queued_on !== null && queued[queued_on]?.kind === "run";

/** While a job or a rule has the day's hands, what runs once it is done: a rule's place, Next, or otherwise. The rules under Next
 *  have their turn once nothing of it can have the hands. */
function turn({ view, day }: Shown): number | "next" | "otherwise" | null {
  // Next, and a run of it, are the player's alone
  const own = day.owner === view.days[0]?.owner, ruled = ruleAhead(day) !== null;
  if (!ruled && (day.rule_on !== null || day.job === null && !(own && hoursOn(view)) || (own && onRun(view)))) return null;
  const rule = ruled ? undefined : day.holding.find((n) => !day.passed.includes(n) && day.rules[n]!.when.kind !== "otherwise");
  if (rule !== undefined && !(isUnder(day, rule) && view.queued_before)) return rule;
  return own && view.queued_can && waitingIn(view) > 0 ? "next" : rule ?? "otherwise";
}

const OVER = { need: "rule_need_over", store: "rule_store_over", job: "rule_job_over" } as const;

const overBy = (day: Wire["Day"], n: number): keyof typeof OVER | undefined => day.rules_over.find((o) => o.rule === n)?.over_by;

/** Why the rule at that place can never run again, or nothing where it can. */
export function overSaid(ctx: ScreenContext, day: Wire["Day"], n: number): string {
  const by = overBy(day, n);
  return by ? ctx.word(OVER[by]) : "";
}

const after = (ctx: ScreenContext, { view, day }: Shown): string => afterJob(ctx, view, day);

/** What Next's row says: whose round the entry before the rules goes after, else that Next is what runs once the hands are free, or nothing. */
export function nextSays(ctx: ScreenContext, seen: Shown): string {
  const job = seen.view.queued.map(afterRound).find((name) => name !== null);
  if (dayHurt(ctx, seen.view, seen.day)) return "";
  return job !== undefined ? ctx.word("rule_after", { job: job! }) : turn(seen) === "next" ? after(ctx, seen) : "";
}

/** Of a rule that holds and isn't on: the one that runs once the round in hand is done says after what, which is the job tapped to go
 *  before the rules where one waits (914), else the job in hand (1031). What an answer put in Next goes after both where it has the next
 *  step (1202). One under Next says after what of Next. A later one says which rule is first. */
function heldSaid(ctx: ScreenContext, seen: Shown, n: number): string {
  const { view, day } = seen, then = turn(seen), on = day.rule_on, next = isUnder(day, n) ? view.queued_before ?? null : null;
  if (on === null && typeof then !== "number" && next === null) return "";
  const behind = (first: number): string => ctx.word("rule_behind", { n: String(first + 1) });
  if (on !== null && on < n) return behind(on);
  const first = day.holding.find((m) => !day.passed.includes(m) && !day.background_on.includes(m))!;
  if (first !== n) return behind(first);
  const own = day.owner === view.days[0]!.owner, hours = hoursOn(view) !== undefined;
  const goes = (r: View["queued"][number]): boolean => afterRound(r) !== null || hours && "before_rules" in r && r.before_rules;
  const tapped = own ? view.queued.flatMap((r, i) => (i !== view.queued_on && goes(r) && "name" in r ? [r.name] : [])) : [];
  const job = next ?? (own ? view.queued_next : null) ?? tapped[0] ?? jobInHand(view, day);
  return job === undefined || dayHurt(ctx, view, day) ? "" : ctx.word("rule_after", { job });
}

/** Of the rule that is on where claims or other lines fill the day (SC75): after the claim that ends, and else it can't run. */
function claimedSaid(ctx: ScreenContext, view: View, day: Wire["Day"]): string {
  if (dayHurt(ctx, view, day)) return "";
  const job = day.claims.find((c) => c.ends)?.name;
  return job ? ctx.word("rule_after", { job }) : ctx.word("rule_passed");
}

/** Why it is or isn't on. Of a rule that waits on two things, the first of them that doesn't hold is named. */
function reason(ctx: ScreenContext, seen: Shown, rule: Draft, n: number): string {
  const { view, day } = seen, then = turn(seen);
  const over = overSaid(ctx, day, n);
  if (over) return over;
  if (day.rule_on === n) return !noMixOn(day) ? onSaid(ctx, seen, rule, n) : day.mix_has === 0 && day.crew_has === null ? claimedSaid(ctx, view, day) : "";
  if (day.background_on.includes(n)) return onSaid(ctx, seen, rule, n);   // its background job runs by it, and another may have the hands
  if (day.passed.includes(n)) return cantRun(ctx, view, rule);
  // behind a rule that has the hands, otherwise waits whether or not Next goes before it
  if (rule.when?.kind === "otherwise" && (then === "otherwise" || ruleAhead(day) !== null)) return after(ctx, seen);
  if (day.holding.includes(n)) return heldSaid(ctx, seen, n);
  const when = day.and_waits.includes(n) ? rule.and_when : rule.when;
  const named = rule.and_when && when ? nameOf(ctx, view, when) : "";
  if (!onStore(when)) return when && when.kind !== "otherwise" ? notThere(ctx, view, when) : "";
  const held = holds(ctx, view, when);
  if (held === null) return named;
  const now = ctx.word("rule_now", { n: held });
  return named ? `${named} ${now}` : now;
}

/** What the rule's store holds now, in the kind that its first mark is kept in. */
function holds(ctx: ScreenContext, view: View, when: StoreRule): string | null {
  const held = heldIn(ctx, view, when.store), cap = capOf(view, when.store);
  if (held === null) return null;
  return when.comes_on.kind === "share" && cap !== null ? `${Math.floor((held * 100) / cap)}%` : itemsStored(view.stores.find((s) => s.store === when.store), held);
}

/** Of a rule that is on: from what its store holds to the mark where it lets go, by the first store it waits on (1033). */
function onSaid(ctx: ScreenContext, { view, day }: Shown, rule: Draft, at: number): string {
  if (!day.background_on.includes(at) && dayHurt(ctx, view, day)) return "";   // a load is laid with them in bed
  const when = [rule.when, rule.and_when].find(onStore), n = when ? holds(ctx, view, when) : null;
  const until = when ? goesAt(when, capOf(view, when.store)) : null;
  return n === null || until === null ? ctx.word("rule_on") : ctx.word("rule_on_at", { n, until });
}

/** Of a rule that taps, the first store its job is short of (1029), and "can't run" where there is none. A line whose block names no
 *  store is short by its price. */
function cantRun(ctx: ScreenContext, view: View, rule: Draft): string {
  const card = rule.kind === "tap" ? view.cards.find((c) => c.card === rule.card) : undefined;
  const lacks = card?.blocked?.short[0] ?? card?.price.find((p) => p.have_units !== null && shortBy(p) > 0);
  return lacks ? ctx.word("rule_lacks", { item: lacks.name }) : ctx.word("rule_passed");
}

/** A need or a season that isn't there, a season's name with a small first letter. */
function notThere(ctx: ScreenContext, view: View, when: Rule["when"]): string {
  const name = nameOf(ctx, view, when);
  return ctx.word("rule_not", { what: when.kind === "season" ? small(name) : name });
}

function nameOf(ctx: ScreenContext, view: View, when: Rule["when"]): string {
  if (when.kind === "otherwise") return ctx.word("rule_else");
  if (when.name) return when.name;
  if (when.kind === "store") return view.stores.find((s) => s.store === when.store)?.name ?? "\u2014";
  return view.rule_needs.find((r) => when.kind === "need" && r.need === when.need)?.name ?? "\u2014";
}

function thingOf(ctx: ScreenContext, view: View, when: Rule["when"]): Thing {
  const name = nameOf(ctx, view, when);
  if (!onStore(when)) return { name, store: null };
  const cap = capOf(view, when.store), held = heldIn(ctx, view, when.store);
  const store = view.stores.find((s) => s.store === when.store);
  const says = held === null ? "" : cap === null ? ctx.word("rule_now", { n: itemsStored(store, held) }) : ctx.word("rule_now_of", { n: itemsStored(store, held), cap: itemsHeld(cap) });
  return { name, store: { on: when, cap, held: says } };
}

function heldIn(ctx: ScreenContext, view: View, store: string): number | null {
  const at = view.stores.find((s) => s.store === store)?.now;
  return at ? heldAt(at, ctx.now()) : null;
}

/** Its mix has been emptied, so the row that is on says that the day is idle under it (802). */
const idles = ({ view }: Shown, rule: Draft): boolean =>
  rule.kind === "mix" && view.mixes.some((m) => m.mix === rule.mix && emptied(view, m.parts));

export function shownOf(ctx: ScreenContext, seen: Shown, { rule, id, n, number }: Entry, open: number | null, set: (slot: Slot) => boolean): RuleShown {
  const { view, day } = seen, { when, and_when } = rule;
  const follows = (slot: Slot, w: Rule["when"] | null | undefined): boolean => !!and_when && onStore(w) && !set(slot) && untouched(w, capOf(view, w.store));
  // what is for otherwise runs only while no job of the player's, and no mix of their queue's, has the day
  // with nothing set in it, a town mix that somebody is on still runs: whatever is open
  const down = dayHurt(ctx, view, day);
  const townsOwn = day.kind === "town_mix" || townMixOf(view, day) !== undefined;
  const rest = (rule.kind !== null || townsOwn) && day.rule_on === null && day.job === null && !noMixOn(day) && day.running === day.active && !down;
  const stopped = rule.kind === "mix" ? stoppedSaid(ctx, view.mixes.find((m) => m.mix === rule.mix)) : "";
  const on = id === FALLBACK ? rest && !stopped : n >= 0 && day.rule_on === n && !noMixOn(day) && !down;   // the server runs no rule of a stopped mix
  return {
    rule, number, marks: (on: StoreRule) => ruleMarks(ctx, on),
    thing: when ? thingOf(ctx, view, when) : { name: "", store: null },
    also: and_when ? thingOf(ctx, view, and_when) : null,
    follows: { when: follows("when", when), and_when: follows("and_when", and_when) },
    runs: rule.kind === "tap" ? rule.name ?? view.cards.find((c) => c.card === rule.card)?.name ?? "" : rule.kind === "mix" ? view.mixes.find((m) => m.mix === rule.mix)?.name ?? "" : "",
    why: on && idles(seen, rule) ? ctx.word("idle") : id === DRAFT ? "" : id !== FALLBACK ? (stopped && overBy(day, n) === "job" ? "" : reason(ctx, seen, rule, n)) : stopped ? "" : rest ? ctx.word("rule_on") : turn(seen) === "otherwise" || ruleAhead(day) !== null ? after(ctx, seen) : "",
    stopped: stopped || (day.kind === "town_mix" && rule.kind === null && id === FALLBACK ? ctx.word("town_open") : ""),
    on,
    passed: day.passed.includes(n) || overSaid(ctx, day, n) !== "",
    open: open === id,
    draft: id === DRAFT,
    fixed: id === FALLBACK,
    // the mix for otherwise stays last (SC75), and the new rule has no place yet
    movable: id === DRAFT || rule.when?.kind === "otherwise" ? null : String(id),
    when: { groups: waitGroups(ctx, view, when), value: waitId(when) },
    and: { groups: andGroups(ctx, view, when, and_when), value: waitId(and_when) },
    use: { groups: useGroups(ctx, view, day, rule), value: useId(rule) },
  };
}

/** Otherwise where no rule says it. */
export const otherwise = (mix: string | null): Draft => {
  const when = { kind: "otherwise" as const };
  return mix === null ? { kind: null, when, and_when: null } : { kind: "mix", when, and_when: null, mix };
};

/** Where Next's row stands among these, and the row for jobs with one place right before it. */
export const nextIn = ({ day }: Shown, all: readonly Entry[]): number => endOf(all.map((e) => e.rule)) - (day.under_next ?? 0);

/** The list's rows in order: the rules, the new one right above Next, and otherwise's mix where no rule says it. */
export function entries(seen: Shown, draft: Draft | null, idAt: (n: number) => number): Entry[] {
  const { rules, active } = seen.day;
  const out: Omit<Entry, "number">[] = rules.map((rule, n) => ({ rule, id: idAt(n), n }));
  if (draft) out.splice(nextAt(seen.day), 0, { rule: draft, id: DRAFT, n: DRAFT });
  if (endOf(rules) === rules.length && (active !== null || partOpen(seen.view, "mix"))) out.push({ rule: otherwise(active), id: FALLBACK, n: FALLBACK });
  return out.map((e, at) => ({ ...e, number: e.rule.when?.kind === "otherwise" ? "" : String(at + 1) }));
}
