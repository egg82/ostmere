// The changes a row can ask of the list (SC75), and the list's own state that they read and set.
import type { Ahead } from "./ahead";
import { capOf, firstMarks, marked, untouched } from "./level";
import type { Hooks } from "./row";
import type { RuleRow } from "./rulerow";
import { andOn, close, picked, waitsOn } from "./rulechoices";
import { endOf, isRule, isUnder, moved, nextAt, onStore, type Draft, type Rule, type Slot } from "./ruleset";
import { DRAFT, FALLBACK, NEXT, ORDER, otherwise, type Shown } from "./shown";

export type ToDay = (owner: string, mix: string, made?: (mix: string) => void) => void;

export interface List {
  readonly ahead: Ahead;
  readonly toDay: ToDay;
  /** The button that starts a new rule. */
  readonly start: HTMLButtonElement;
  now: Shown | null;
  /** The id of the rule last moved, until it has been said where it stands. */
  moved: number | null;
  rows: Map<string, RuleRow>;
  /** The row of the rule for jobs with one place, which is not in `rows`. */
  order: { focus(): void } | null;
  /** Each rule's id by its place. */
  known: ReadonlyMap<string, number>[];
  /** The id of the rule that is open, one at a time. */
  open: number | null;
  draft: Draft | null;
  /** The "until" marks the player set, each by its rule's id and which of its two things. */
  own: Set<string>;
  redraw(): void;
}

export const idAt = (list: List, n: number): number => [...list.known[n]!.values()][0]!;
export const rowOf = (list: List, id: number): RuleRow | undefined => list.rows.get(`${list.now!.day.owner} ${id}`);
const underOf = (list: List): number | null => list.now!.day.under_next ?? null;   // a server of the image before this one has none
const send = (list: List, rules: Rule[], under = underOf(list)): void => { list.ahead.rules(list.now!.day.owner, rules, under); };

export const isSet = (list: List, id: number) => (slot: Slot): boolean => list.own.has(`${id} ${slot}`);
const SLOTS: readonly Slot[] = ["when", "and_when"];

/** The rule of this id as the list has it now, and its place. */
export function found(list: List, id: number): { rule: Draft; n: number } | null {
  if (id === DRAFT) return list.draft && { rule: list.draft, n: DRAFT };
  const n = list.known.findIndex((_, i) => idAt(list, i) === id);
  const rule = list.now!.day.rules[n];
  return rule ? { rule, n } : null;
}

function change(list: List, id: number, to: Draft): void {
  if (id === DRAFT) { list.draft = to; list.redraw(); return; }
  // only the new rule lacks either
  if (!isRule(to)) return;
  if (id === FALLBACK) {
    if (to.kind === "mix") list.ahead.mix(list.now!.day.owner, to.mix);
    return;
  }
  const at = found(list, id);
  if (at) send(list, list.now!.day.rules.map((r, i) => (i === at.n ? to : r)));
}

function newMix(list: List, id: number): void {
  const owner = list.now!.day.owner;
  list.toDay(owner, "", (mix) => {
    const at = list.now?.day.owner === owner ? found(list, id) : null;
    const rule = id === FALLBACK ? { when: { kind: "otherwise" as const }, and_when: null } : at?.rule;
    if (rule) change(list, id, { kind: "mix", when: rule.when, and_when: rule.and_when, mix });
  });
}

function add(list: List): void {
  const { draft } = list;
  if (!draft || !isRule(draft)) return;
  const { day } = list.now!, at = nextAt(day);
  list.draft = list.open = null;
  send(list, [...day.rules.slice(0, at), draft, ...day.rules.slice(at)]);
  const made = idAt(list, at);
  for (const slot of SLOTS) if (list.own.delete(`${DRAFT} ${slot}`)) list.own.add(`${made} ${slot}`);
  rowOf(list, made)?.focus();
}

/** The rule of this id, or Next's row, takes the place of the one of the id `to`: a rule that passes Next changes sides. */
export function moveRule(list: List, id: number, to: number): void {
  const { day } = list.now!, under = underOf(list);
  const ids = day.rules.map((_, n) => idAt(list, n));
  if (under !== null) ids.splice(nextAt(day), 0, NEXT);
  const from = ids.indexOf(id), there = ids.indexOf(to);
  if (from < 0 || there < 0 || from === there) return;
  const now = moved(ids, from, there), rules = now.filter((x) => x !== NEXT).map((x) => found(list, x)!.rule as Rule);
  list.moved = id;
  send(list, rules, under === null ? null : Math.max(0, endOf(rules) - now.indexOf(NEXT)));
}

/** What the button that shuts the open rule does: the new one's Back, or another's close. */
export function shutOpen(list: List): void {
  if (list.open === null) return;
  const hooks = rowHooks(list, list.open);
  if (list.open === DRAFT) hooks.back();
  else hooks.toggle(false);
}

/** What one row can ask for. */
export function rowHooks(list: List, id: number): Hooks {
  const rule = (): Draft => (id === FALLBACK ? otherwise(list.now!.day.active) : found(list, id)!.rule);
  const near = (to: Draft): Draft => close(list.now!.view, to, isSet(list, id));
  return {
    toggle: (on) => {
      list.draft = null;
      list.open = on ? id : null;
      list.redraw();
      (id === ORDER ? list.order : rowOf(list, id))?.focus();
    },
    pickWhen: (value) => { change(list, id, near(waitsOn(list.now!.view, list.now!.day, rule(), value, id === DRAFT))); },
    pickAnd: (value) => {
      if (value === "") list.own.delete(`${id} and_when`);
      change(list, id, near(andOn(list.now!.view, list.now!.day, rule(), value, id === DRAFT)));
    },
    pickUse: (value) => {
      if (value === "new") newMix(list, id);
      else change(list, id, picked(rule(), value));
    },
    side: (slot, over) => {
      const at = rule(), when = at[slot];
      if (!onStore(when) || when.over === over) return;
      list.own.delete(`${id} ${slot}`);
      change(list, id, near({ ...at, [slot]: { ...when, over, ...firstMarks(over, capOf(list.now!.view, when.store)) } }));
    },
    mark: (slot, which, to) => {
      const at = rule(), when = at[slot];
      if (!onStore(when)) return;
      const cap = capOf(list.now!.view, when.store);
      const follows = !!at.and_when && !isSet(list, id)(slot) && untouched(when, cap);
      if (which === "lets_go") list.own.add(`${id} ${slot}`);
      change(list, id, { ...at, [slot]: marked(when, which, to, cap, follows) ?? { ...when, [which]: to } });
    },
    remove: () => {
      const at = found(list, id);
      if (!at) return;
      list.open = null;
      const { day } = list.now!, under = underOf(list);
      send(list, day.rules.filter((_, i) => i !== at.n), under !== null && isUnder(day, at.n) ? under - 1 : under);
      const next = list.now!.day.rules.length > at.n ? rowOf(list, idAt(list, at.n)) : undefined;
      if (next) next.focus();
      else list.start.focus();
    },
    add: () => { add(list); },
    back: () => { list.draft = list.open = null; list.redraw(); list.start.focus(); },
    openMix: (mix) => { list.toDay(list.now!.day.owner, mix); },
  };
}
