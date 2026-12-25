// The day's rules, first to last (SC75): what each says and why it is or isn't on, which one is open, the new one, and the changes to the list.
import type { Wire } from "../../../api/reset";
import { el, keyed, setText, tapFeedback } from "../../../ui/dom";
import { heldAt, itemsHeld } from "../../shell/amounts";
import type { ScreenContext, View } from "../../shell/screen";
import { Doing } from "../../work/doing";
import { percent } from "../facts";
import { capOf, firstMarks, markText, valueOf } from "./level";
import { ruleRow, type Hooks, type RuleRow, type RuleShown } from "./rulerow";
import { canMake, picked, useGroups, useId, waitGroups, waitId, waitsOn } from "./rulechoices";
import { moved, onStore, setRules, type Rule, type StoreRule } from "./ruleset";

/** api/game/requests.py, MOST_ROWS. */
const MOST_RULES = 200;

/** The row of a rule that isn't in the list yet, and of the mix for otherwise where no rule says it. */
const DRAFT = -1;
const FALLBACK = -2;

/** A number for each rule that its row lives by through changes and moves: an unchanged one keeps its own, a changed one that of its place. */
function ids(before: ReadonlyMap<string, number>[], rules: readonly Rule[], next: () => number): ReadonlyMap<string, number>[] {
  const signs = rules.map((r) => JSON.stringify(setRules("", [r])));
  const free = new Set(before.map((_, i) => i));
  const same = signs.map((sign) => {
    const at = [...free].find((i) => before[i]!.has(sign));
    if (at !== undefined) free.delete(at);
    return at;
  });
  return signs.map((sign, n) => {
    const at = same[n] ?? (free.delete(n) ? n : undefined);
    return new Map([[sign, at === undefined ? next() : [...before[at]!.values()][0]!]]);
  });
}

interface Shown { view: View; day: Wire["Day"] }

export function ruleList(ctx: ScreenContext, toDay: (owner: string, mix: string, made?: (mix: string) => void) => void): { node: HTMLElement; draw(view: View, day: Wire["Day"]): void } {
  const node = el("section", "mix-rules");
  const list = el("ol", "rule-list");
  const make = el("div", "rule-new");
  const start = el("button", "quiet-button rule-make");
  const full = el("p", "rule-full");
  const doing = new Doing(ctx, () => { list.setAttribute("aria-busy", String(doing.busy)); });
  let rows = new Map<string, RuleRow>();
  let now: Shown | null = null;
  let known: ReadonlyMap<string, number>[] = [];
  let made = 0;
  /** The id of the rule that is open, one at a time. */
  let open: number | null = null;
  let draft: Rule | null = null;
  start.type = "button";
  make.append(start, full);
  node.append(list, make, doing.said);

  const redraw = (): void => { if (now) draw(now.view, now.day); };
  const idAt = (n: number): number => [...known[n]!.values()][0]!;
  const rowOf = (id: number): RuleRow | undefined => rows.get(`${now!.day.owner} ${id}`);
  const send = (rules: Rule[]): Promise<void> => doing.ask(setRules(now!.day.owner, rules)).then(() => undefined);

  /** The rule of this id as the list has it now, and its place. */
  function found(id: number): { rule: Rule; n: number } | null {
    if (id === DRAFT) return draft && { rule: draft, n: DRAFT };
    const n = known.findIndex((_, i) => idAt(i) === id);
    const rule = now!.day.rules[n];
    return rule ? { rule, n } : null;
  }

  function change(id: number, to: Rule): Promise<void> {
    if (id === DRAFT) { draft = to; redraw(); return Promise.resolve(); }
    if (id === FALLBACK) {
      if (to.kind !== "mix") return Promise.resolve();
      return doing.ask({ kind: "run_mix", owner: now!.day.owner, mix: to.mix }).then(() => undefined);
    }
    const at = found(id);
    return at ? send(now!.day.rules.map((r, i) => (i === at.n ? to : r))) : Promise.resolve();
  }

  function newMix(id: number): void {
    const owner = now!.day.owner;
    toDay(owner, "", (mix) => {
      const at = now?.day.owner === owner ? found(id) : null;
      const when = id === FALLBACK ? { kind: "otherwise" as const } : at?.rule.when;
      if (when) void change(id, { kind: "mix", when, mix });
    });
  }

  function add(): void {
    if (!draft || useId(draft) === "") return;
    const rules = now!.day.rules, at = rules.findIndex((r) => r.when.kind === "otherwise");
    const next = at < 0 ? [...rules, draft] : [...rules.slice(0, at), draft, ...rules.slice(at)];
    draft = open = null;
    void send(next).then(() => { rowOf(idAt(at < 0 ? next.length - 1 : at))?.focus(); });
  }

  function hooks(id: number): Hooks {
    const rule = (): Rule => (id === FALLBACK ? { kind: "mix", when: { kind: "otherwise" }, mix: now!.day.active! } : found(id)!.rule);
    return {
      busy: () => doing.busy,
      change: (to) => change(id, to),
      toggle: (on) => {
        draft = null;
        open = on ? id : null;
        redraw();
        rowOf(id)?.focus();
      },
      pickWhen: (value) => { void change(id, waitsOn(now!.view, now!.day, rule(), value, id === DRAFT)); },
      pickUse: (value) => {
        if (value === "new") newMix(id);
        else void change(id, picked(rule(), value));
      },
      side: (over) => {
        const at = rule();
        if (!onStore(at.when) || at.when.over === over) return;
        void change(id, { ...at, when: { ...at.when, over, ...firstMarks(over, capOf(now!.view, at.when.store)) } });
      },
      move: (by) => {
        const at = found(id);
        const next = at && moved(now!.day.rules, at.n, by);
        if (next) void send(next);
      },
      remove: () => {
        const at = found(id);
        if (!at) return;
        open = null;
        void send(now!.day.rules.filter((_, i) => i !== at.n)).then(() => {
          const next = now!.day.rules.length > at.n ? rowOf(idAt(at.n)) : undefined;
          if (next) next.focus();
          else start.focus();
        });
      },
      add,
      back: () => { draft = open = null; redraw(); start.focus(); },
      openMix: (mix) => { toDay(now!.day.owner, mix); },
    };
  }

  start.addEventListener("click", () => {
    tapFeedback();
    const first = waitGroups(ctx, now!.view)[0]?.choices[0];
    if (!first) return;
    draft = waitsOn(now!.view, now!.day, { kind: "mix", when: { kind: "otherwise" }, mix: now!.view.mixes[0]?.mix ?? "" }, first.id, true);
    open = DRAFT;
    redraw();
    const row = rowOf(DRAFT)!;
    row.when.open(() => { row.use.open(); });
  });

  /** Why it is or isn't on. */
  function reason({ view, day }: Shown, rule: Rule, n: number): string {
    if (day.rule_on === n) return ctx.word("rule_on");
    if (day.passed.includes(n)) return ctx.word("rule_passed");
    if (day.holding.includes(n)) return day.rule_on !== null && day.rule_on < n ? ctx.word("rule_behind", { n: String(day.rule_on + 1) }) : "";
    const { when } = rule;
    if (!onStore(when)) return "";
    const held = heldIn(view, when.store);
    if (held === null) return "";
    const cap = capOf(view, when.store);
    return ctx.word("rule_now", { n: when.at.kind === "share" && cap !== null ? `${percent(Math.round((held / cap) * 100) * 100)}%` : itemsHeld(held) });
  }

  function heldIn(view: View, store: string): number | null {
    const at = view.stores.find((s) => s.store === store)?.now;
    return at ? heldAt(at, ctx.now()) : null;
  }

  function shownOf(seen: Shown, rule: Rule, id: number, n: number, number: string): RuleShown {
    const { view, day } = seen, { when } = rule;
    const store = onStore(when) ? when.store : "";
    const cap = onStore(when) ? capOf(view, store) : null;
    const held = onStore(when) ? heldIn(view, store) : null;
    const marks = (at: StoreRule): string => ctx.word(at.over ? "rule_over" : "rule_under", { n: markText(at.at.kind, valueOf(at.at)), m: markText(at.until.kind, valueOf(at.until)) });
    return {
      rule, number, cap, marks,
      waits: when.kind === "otherwise" ? ctx.word("rule_else") : when.name ?? view.stores.find((s) => s.store === store)?.name ?? view.rule_needs.find((r) => when.kind === "need" && r.need === when.need)?.name ?? "\u2014",
      runs: rule.kind === "tap" ? rule.name ?? view.cards.find((c) => c.card === rule.card)?.name ?? "" : view.mixes.find((m) => m.mix === rule.mix)?.name ?? "",
      why: id === DRAFT ? "" : id === FALLBACK ? (day.rule_on === null ? ctx.word("rule_on") : "") : reason(seen, rule, n),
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
  function entries(seen: Shown): { rule: Rule; id: number; n: number; number: string }[] {
    const { rules, active } = seen.day;
    const out = rules.map((rule, n) => ({ rule, id: idAt(n), n }));
    const other = rules.findIndex((r) => r.when.kind === "otherwise");
    if (draft) out.splice(other < 0 ? out.length : other, 0, { rule: draft, id: DRAFT, n: DRAFT });
    if (other < 0 && active !== null) out.push({ rule: { kind: "mix", when: { kind: "otherwise" }, mix: active }, id: FALLBACK, n: FALLBACK });
    return out.map((e, at) => ({ ...e, number: e.rule.when.kind === "otherwise" ? "" : String(at + 1) }));
  }

  /** A need or a store may go while a new rule waits on it: the rule takes the first that is left, or goes too. */
  function offeredStill(view: View, day: Wire["Day"], rule: Rule): void {
    const offered = waitGroups(ctx, view).flatMap((g) => g.choices);
    if (offered.some((c) => c.id === waitId(rule.when))) return;
    draft = offered[0] ? waitsOn(view, day, rule, offered[0].id, true) : null;
    if (!draft) open = null;
  }

  function draw(view: View, day: Wire["Day"]): void {
    doing.draw(view);
    if (now && now.day.owner !== day.owner) {
      doing.forget();
      draft = open = null;
      known = [];
    }
    const seen = now = { view, day };
    known = ids(known, day.rules, () => ++made);
    if (open !== null && open >= 0 && !found(open)) open = null;
    if (draft) offeredStill(view, day, draft);
    const holds = list.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
    const before = rows;
    const all = entries(seen);
    rows = keyed(list, all, (e) => `${day.owner} ${e.id}`, rows, (e) => ruleRow(ctx, hooks(e.id)));
    for (const [key, row] of before) if (rows.get(key) !== row) row.shut();
    for (const e of all) rowOf(e.id)!.draw(shownOf(seen, e.rule, e.id, e.n, e.number));
    if (holds?.isConnected && document.activeElement !== holds) holds.focus({ preventScroll: true });
    start.hidden = draft !== null || day.rules.length >= MOST_RULES || !canMake(view);
    full.hidden = day.rules.length < MOST_RULES;
    setText(start, ctx.word("new_rule"));
    setText(full, ctx.word("rules_full"));
  }

  return { node, draw };
}
