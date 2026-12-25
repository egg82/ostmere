// The day's rules, first to last (SC75): the list on the page, which one is open, and the new one.
import type { Wire } from "../../../api/reset";
import { el, keyed, setText, tapFeedback } from "../../../ui/dom";
import type { ScreenContext, View } from "../../shell/screen";
import { Doing } from "../../work/doing";
import { found, rowHooks, rowOf, idAt, type List, type ToDay } from "./changes";
import { canMake, firstWait, waitGroups, waitId, waitsOn } from "./rulechoices";
import { ruleRow, type RuleRow } from "./rulerow";
import { setRules, type Rule } from "./ruleset";
import { DRAFT, entries, shownOf } from "./shown";

/** api/game/requests.py, MOST_ROWS. */
const MOST_RULES = 200;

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

/** A need or a store may go while a new rule waits on it: the rule takes the first that is left, or goes too. */
function offeredStill(ctx: ScreenContext, list: List, view: View, day: Wire["Day"], rule: Rule): void {
  const offered = waitGroups(ctx, view).flatMap((g) => g.choices);
  if (offered.some((c) => c.id === waitId(rule.when))) return;
  const first = firstWait(waitGroups(ctx, view));
  list.draft = first ? waitsOn(view, day, rule, first.id, true) : null;
  if (!list.draft) list.open = null;
}

type Shows = { node: HTMLElement; draw(view: View, day: Wire["Day"]): void; show(at: { rule?: number; store?: string }): void };

export function ruleList(ctx: ScreenContext, toDay: ToDay): Shows {
  const node = el("section", "mix-rules");
  const ol = el("ol", "rule-list");
  const make = el("div", "rule-new");
  const start = el("button", "quiet-button rule-make");
  const full = el("p", "rule-full");
  const doing = new Doing(ctx, () => { ol.setAttribute("aria-busy", String(doing.busy)); });
  let made = 0;
  const list: List = {
    doing, toDay, start, now: null, rows: new Map(), known: [], open: null, draft: null,
    redraw: () => { if (list.now) draw(list.now.view, list.now.day); },
  };
  start.type = "button";
  make.append(start, full);
  node.append(ol, make, doing.said);

  /** A new rule that waits on `value`, or on the first thing there is, with what it runs still to be picked. */
  function begin(value?: string): RuleRow | undefined {
    const { view, day } = list.now!;
    const waits = value ?? firstWait(waitGroups(ctx, view))?.id;
    if (!waits) return undefined;
    list.draft = waitsOn(view, day, { kind: "mix", when: { kind: "otherwise" }, mix: view.mixes[0]?.mix ?? "" }, waits, true);
    list.open = DRAFT;
    list.redraw();
    return rowOf(list, DRAFT);
  }

  start.addEventListener("click", () => {
    tapFeedback();
    const row = begin();
    row?.when.open(() => { row.use.open(); });
  });

  function show({ rule, store }: { rule?: number; store?: string }): void {
    if (!list.now) return;
    if (store !== undefined) { if (list.now.day.rules.length < MOST_RULES) begin(`store ${store}`)?.focus(); return; }
    if (rule === undefined || !list.now.day.rules[rule]) return;
    list.draft = null;
    list.open = idAt(list, rule);
    list.redraw();
    rowOf(list, list.open)?.focus();
  }

  function draw(view: View, day: Wire["Day"]): void {
    doing.draw(view);
    if (list.now && list.now.day.owner !== day.owner) {
      doing.forget();
      list.draft = list.open = null;
      list.known = [];
    }
    const seen = list.now = { view, day };
    list.known = ids(list.known, day.rules, () => ++made);
    if (list.open !== null && list.open >= 0 && !found(list, list.open)) list.open = null;
    if (list.draft) offeredStill(ctx, list, view, day, list.draft);
    const holds = ol.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
    const before = list.rows;
    const all = entries(seen, list.draft, (n) => idAt(list, n));
    list.rows = keyed(ol, all, (e) => `${day.owner} ${e.id}`, list.rows, (e) => ruleRow(ctx, rowHooks(list, e.id)));
    for (const [key, row] of before) if (list.rows.get(key) !== row) row.shut();
    for (const e of all) rowOf(list, e.id)!.draw(shownOf(ctx, seen, e, list.open));
    if (holds?.isConnected && document.activeElement !== holds) holds.focus({ preventScroll: true });
    start.hidden = list.draft !== null || day.rules.length >= MOST_RULES || !canMake(view);
    full.hidden = day.rules.length < MOST_RULES;
    setText(start, ctx.word("new_rule"));
    setText(full, ctx.word("rules_full"));
  }

  return { node, draw, show };
}
