// The changes a row can ask of the list (SC75), and the list's own state that they read and set.
import type { Doing } from "../../work/doing";
import { capOf, firstMarks } from "./level";
import type { Hooks } from "./row";
import type { RuleRow } from "./rulerow";
import { picked, waitsOn } from "./rulechoices";
import { isRule, moved, onStore, setRules, type Draft, type Rule } from "./ruleset";
import { DRAFT, FALLBACK, type Shown } from "./shown";

export type ToDay = (owner: string, mix: string, made?: (mix: string) => void) => void;

export interface List {
  readonly doing: Doing;
  readonly toDay: ToDay;
  /** The button that starts a new rule. */
  readonly start: HTMLButtonElement;
  now: Shown | null;
  rows: Map<string, RuleRow>;
  /** Each rule's id by its place. */
  known: ReadonlyMap<string, number>[];
  /** The id of the rule that is open, one at a time. */
  open: number | null;
  draft: Draft | null;
  redraw(): void;
}

export const idAt = (list: List, n: number): number => [...list.known[n]!.values()][0]!;
export const rowOf = (list: List, id: number): RuleRow | undefined => list.rows.get(`${list.now!.day.owner} ${id}`);
const send = (list: List, rules: Rule[]): Promise<void> => list.doing.ask(setRules(list.now!.day.owner, rules)).then(() => undefined);

/** The rule of this id as the list has it now, and its place. */
export function found(list: List, id: number): { rule: Draft; n: number } | null {
  if (id === DRAFT) return list.draft && { rule: list.draft, n: DRAFT };
  const n = list.known.findIndex((_, i) => idAt(list, i) === id);
  const rule = list.now!.day.rules[n];
  return rule ? { rule, n } : null;
}

function change(list: List, id: number, to: Draft): Promise<void> {
  if (id === DRAFT) { list.draft = to; list.redraw(); return Promise.resolve(); }
  // only the new rule lacks either
  if (!isRule(to)) return Promise.resolve();
  if (id === FALLBACK) {
    if (to.kind !== "mix") return Promise.resolve();
    return list.doing.ask({ kind: "run_mix", owner: list.now!.day.owner, mix: to.mix }).then(() => undefined);
  }
  const at = found(list, id);
  return at ? send(list, list.now!.day.rules.map((r, i) => (i === at.n ? to : r))) : Promise.resolve();
}

function newMix(list: List, id: number): void {
  const owner = list.now!.day.owner;
  list.toDay(owner, "", (mix) => {
    const at = list.now?.day.owner === owner ? found(list, id) : null;
    const rule = id === FALLBACK ? { when: { kind: "otherwise" as const } } : at?.rule;
    if (rule) void change(list, id, { kind: "mix", when: rule.when, mix });
  });
}

function add(list: List): void {
  const { draft } = list;
  if (!draft || !isRule(draft)) return;
  const rules = list.now!.day.rules, at = rules.findIndex((r) => r.when.kind === "otherwise");
  const next = at < 0 ? [...rules, draft] : [...rules.slice(0, at), draft, ...rules.slice(at)];
  list.draft = list.open = null;
  // refused, or no answer: the list has not grown
  void send(list, next).then(() => { if (list.now!.day.rules.length > rules.length) rowOf(list, idAt(list, at < 0 ? next.length - 1 : at))?.focus(); });
}

/** What one row can ask for. */
export function rowHooks(list: List, id: number): Hooks {
  const rule = (): Draft => (id === FALLBACK ? { kind: "mix", when: { kind: "otherwise" }, mix: list.now!.day.active! } : found(list, id)!.rule);
  return {
    busy: () => list.doing.busy,
    change: (to) => change(list, id, to),
    toggle: (on) => {
      list.draft = null;
      list.open = on ? id : null;
      list.redraw();
      rowOf(list, id)?.focus();
    },
    pickWhen: (value) => { void change(list, id, waitsOn(list.now!.view, list.now!.day, rule(), value, id === DRAFT)); },
    pickUse: (value) => {
      if (value === "new") newMix(list, id);
      else void change(list, id, picked(rule(), value));
    },
    side: (over) => {
      const at = rule();
      if (!onStore(at.when) || at.when.over === over) return;
      void change(list, id, { ...at, when: { ...at.when, over, ...firstMarks(over, capOf(list.now!.view, at.when.store)) } });
    },
    move: (by) => {
      const at = found(list, id);
      const next = at && moved(list.now!.day.rules, at.n, by);
      if (next) void send(list, next);
    },
    remove: () => {
      const at = found(list, id);
      if (!at) return;
      list.open = null;
      void send(list, list.now!.day.rules.filter((_, i) => i !== at.n)).then(() => {
        const next = list.now!.day.rules.length > at.n ? rowOf(list, idAt(list, at.n)) : undefined;
        if (next) next.focus();
        else list.start.focus();
      });
    },
    add: () => { add(list); },
    back: () => { list.draft = list.open = null; list.redraw(); list.start.focus(); },
    openMix: (mix) => { list.toDay(list.now!.day.owner, mix); },
  };
}
