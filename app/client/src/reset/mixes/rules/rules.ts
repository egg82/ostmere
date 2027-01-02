// The day's rules, first to last (SC75): the list on the page, which one is open, and the new one.
import type { Wire } from "../../../api/reset";
import { el, place as placeIn, rekey, setText, tapFeedback } from "../../../ui/dom";
import { Layer } from "../../../ui/back";
import { moveRows, type Moves } from "../../../ui/handle/rows";
import type { ScreenContext, View, Where } from "../../shell/screen";
import { Doing } from "../../work/doing";
import type { Drafts } from "../drafts";
import { mixEntry } from "../list/pick";
import { personOf, placesOf } from "../list/places";
import { Ahead, marksOn } from "./ahead";
import { found, isSet, moveRule, rowHooks, rowOf, idAt, shutOpen, type List, type ToDay } from "./changes";
import { canMake, close, waitGroups, waitId, waitsOn } from "./rulechoices";
import { ruleRow, type RuleRow } from "./rulerow";
import { nextAt, rulesOpen, setRules, type Draft, type Rule } from "./ruleset";
import { nextRow } from "./next";
import { orderRow } from "./order";
import { DRAFT, NEXT, entries, shownOf } from "./shown";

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

/** A need or a store may go while a new rule waits on it: what it waits on is to be picked again, and a job picked for it goes too. */
function offeredStill(ctx: ScreenContext, list: List, view: View, rule: Draft): void {
  const offered = waitGroups(ctx, view).flatMap((g) => g.choices);
  const gone = (w: Draft["when"] | undefined): boolean => !!w && !offered.some((c) => c.id === waitId(w));
  const when = gone(rule.when) ? null : rule.when, and_when = gone(rule.and_when) ? null : rule.and_when;
  if (when === rule.when && and_when === rule.and_when) return;
  list.draft = rule.kind === "tap" ? { kind: null, when, and_when } : { ...rule, when, and_when };
}

/** The day to show: the server's, with what the player has done since and its own marks where their rules now are. */
function seenAs(list: List, theirs: Wire["Day"], next: () => number): Wire["Day"] {
  const day = list.ahead.day(theirs);
  list.known = ids(list.known, day.rules, next);
  if (day.rules === theirs.rules) return day;
  const places = (known: ReadonlyMap<string, number>[]): number[] => known.map((k) => [...k.values()][0]!);
  return marksOn(day, theirs, places(list.known), places(ids(list.known, theirs.rules, next)));
}

/** Where the row last moved now stands, for a screen reader: a rule among the rules, and Next among them and itself. */
function rested(ctx: ScreenContext, list: List, place: HTMLElement): void {
  const { day } = list.now!, { rules } = day, next = list.moved === NEXT;
  const at = next ? nextAt(day) : rules.findIndex((_, i) => idAt(list, i) === list.moved);
  list.moved = null;
  if (at >= 0) setText(place, ctx.word("bar_need", { n: String(at + 1), all: String(rules.filter((r) => r.when.kind !== "otherwise").length + Number(next)) }));
}

const ruleMoves = (ctx: ScreenContext, root: HTMLElement, list: List): Moves => moveRows({
  root,
  labels: () => ({ handle: ctx.word("row_handle"), up: ctx.word("rule_up"), down: ctx.word("rule_down") }),
  move: (key, to) => { moveRule(list, Number(key), Number(to)); },
  later: (run) => { ctx.press.whenOver(run); },
});

/** Each row draws what it shows; Otherwise's mix, at rest, has `head` under it. */
function drawRows(ctx: ScreenContext, list: List, seen: NonNullable<List["now"]>, all: ReturnType<typeof entries>, head: ReturnType<typeof mixEntry>): void {
  let headed = false;
  // somebody who can be moved has the list there with no mix of their own too: what runs is their town mix's or their crew's
  const moved = placesOf(seen.view, personOf(seen.view, seen.day), seen.day).length > 0;
  for (const e of all) {
    const shown = shownOf(ctx, seen, e, list.open, isSet(list, e.id));
    const rest = shown.fixed && !shown.open ? shown.rule : null;
    const mix = rest?.kind === "mix" ? rest.mix : rest?.kind === null && moved ? seen.day.running ?? "" : null;
    if (mix !== null) { headed = true; head.draw(seen.view, seen.day.owner, mix); }
    rowOf(list, e.id)!.draw(shown, mix === null ? undefined : head.node);
  }
  if (!headed) head.shut();
}

/** The button that starts a new rule, or why there can be no more. */
function drawMake(ctx: ScreenContext, list: List, { view, day }: NonNullable<List["now"]>, full: HTMLElement): void {
  const { start } = list;
  start.hidden = list.draft !== null || day.rules.length >= MOST_RULES || !rulesOpen(view) || !canMake(view);
  full.hidden = day.rules.length < MOST_RULES;
  setText(start, ctx.word("new_rule"));
  setText(full, ctx.word("rules_full"));
}

/** `make` starts a new rule, and stands last on the page (SC84). */
type Shows = { node: HTMLElement; make: HTMLElement; draw(view: View, day: Wire["Day"]): void; show(at: Pick<Where, "rule" | "store" | "filled">): void; /** The list is off the page; what is open in it stays so. */ left(): void };

export function ruleList(ctx: ScreenContext, toDay: ToDay, drafts: Drafts): Shows {
  const node = el("section", "mix-rules");
  const ol = el("ol", "rule-list");
  const make = el("div", "rule-new");
  const start = el("button", "quiet-button rule-make");
  const full = el("p", "rule-full");
  const doing = new Doing(ctx, () => { ol.setAttribute("aria-busy", String(doing.busy)); });
  const other = mixEntry(ctx, drafts, toDay);
  const place = el("p", "heard-only rule-place");
  place.setAttribute("role", "status");
  const ahead = new Ahead(ctx.actions, doing, () => { list.redraw(); }, () => { rested(ctx, list, place); });
  let made = 0;
  /** `theirs` is the day as the server has it. */
  let theirs: Wire["Day"], latest: View;
  const list: List = {
    ahead, toDay, start, now: null, moved: null, rows: new Map(), order: null, known: [], open: null, draft: null, own: new Set(),
    redraw: () => { if (list.now) draw(latest, theirs); },
  };
  const opened = new Layer(() => { shutOpen(list); });
  const moves = ruleMoves(ctx, node, list), withNext = nextRow(ctx, moves), withOrder = orderRow(ctx, list);
  start.type = "button";
  make.append(start, full);
  node.append(ol, doing.said, place);

  /** A new rule with nothing picked, or one already waiting on the `value` it was started from. */
  function begin(value?: string, filled?: Where["filled"]): RuleRow | undefined {
    const { view, day } = list.now!;
    const none: Draft = { kind: null, when: null, and_when: null };
    for (const slot of ["when", "and_when"]) list.own.delete(`${DRAFT} ${slot}`);
    list.draft = filled ? { kind: "tap", when: filled.when, and_when: null, card: filled.card, name: filled.name ?? null } : value === undefined ? none : close(view, waitsOn(view, day, none, value, true), isSet(list, DRAFT));
    list.open = DRAFT;
    list.redraw();
    return rowOf(list, DRAFT);
  }

  start.addEventListener("click", () => {
    tapFeedback();
    const row = begin();
    row?.when.open(() => { row.use.open(); });
  });

  function show({ rule, store, filled }: Pick<Where, "rule" | "store" | "filled">): void {
    if (!list.now) return;
    if (store !== undefined || filled) { if (list.now.day.rules.length < MOST_RULES) begin(store === undefined ? undefined : `store ${store}`, filled)?.focus(); return; }
    if (rule === undefined || !list.now.day.rules[rule]) return;
    list.draft = null;
    list.open = idAt(list, rule);
    list.redraw();
    rowOf(list, list.open)?.focus();
  }

  function draw(view: View, sent: Wire["Day"]): void {
    if (([latest, theirs] = [view, sent], moves.holds(() => { draw(latest, theirs); }))) return;
    doing.draw();
    if (list.now && list.now.day.owner !== sent.owner) {
      doing.forget();
      list.draft = list.open = list.moved = null;
      list.known = [];
    }
    if (list.moved !== null || list.now?.day.owner !== sent.owner) setText(place, "");
    const day = seenAs(list, sent, () => ++made);
    const seen = list.now = { view: list.ahead.view(view), day };
    if (list.open !== null && list.open >= 0 && !found(list, list.open)) list.open = null;
    if (list.draft) offeredStill(ctx, list, view, list.draft);
    const holds = ol.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
    const before = list.rows;
    const all = entries(seen, list.draft, (n) => idAt(list, n));
    list.rows = rekey(all, (e) => `${day.owner} ${e.id}`, list.rows, (e) => ruleRow(ctx, rowHooks(list, e.id), moves));
    for (const [key, row] of before) if (list.rows.get(key) !== row) row.shut();
    drawRows(ctx, list, seen, all, other);
    placeIn(ol, withNext(seen, all, withOrder(seen, all, all.map((e) => rowOf(list, e.id)!.node))));
    moves.drawn();
    opened.set(list.open !== null && node.isConnected);   // an answer may redraw the list after the tab is left
    if (holds?.isConnected && document.activeElement !== holds) holds.focus({ preventScroll: true });
    drawMake(ctx, list, { view, day }, full);
  }

  return { node, make, draw, show, left: () => { opened.set(false); } };
}
