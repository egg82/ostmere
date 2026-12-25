// A new rule (SC75): a need, or a store with which side of a level and where it lets go, and what it does. It goes in before the first "otherwise" rule.
import type { Wire } from "../../../api/reset";
import { el, setText, tapFeedback } from "../../../ui/dom";
import { realStores } from "../../shell/parts";
import { picker, type Choice } from "../../shell/pick/picker";
import type { ScreenContext, View } from "../../shell/screen";
import type { WordId } from "../../shell/words";
import { capOf, firstLevels, marksOf, withLevel, type Cap, type Pair } from "./level";
import { levelField } from "./levelfield";
import type { Rule } from "./ruleset";

/** api/game/requests.py, MOST_ROWS. */
const MOST_RULES = 200;

/** The choice that opens a new mix, which is never a rule's own. */
const NEW = "new";

/** A need's choice in the first picker. No store's id has a space. */
const NEED = "need ";

/** What a rule of this day can do: run a mix, a new one too, and on the player's own day in the opening, tap a card. */
function uses(ctx: ScreenContext, view: View, day: Wire["Day"]): Choice[] {
  const taps = day.owner === view.days[0]!.owner ? view.cards.filter((c) => c.queue_as !== null) : [];
  return [...view.mixes.map((m) => ({ id: `mix ${m.mix}`, text: m.name })), { id: NEW, text: ctx.word("new_mix") }, ...taps.map((c) => ({ id: `tap ${c.card}`, text: c.name }))];
}

/** A store with no limit has nothing to take a part of. */
const limited = (view: View): ReturnType<typeof realStores> => realStores(view).filter((s) => capOf(view, s.store) !== null);

/** What a rule can wait on: a need, then a store with a limit. */
function waits(view: View): Choice[] {
  return [...view.rule_needs.map((n) => ({ id: NEED + n.need, text: n.name })), ...limited(view).map((s) => ({ id: s.store, text: s.name }))];
}

export const canMake = (view: View): boolean => waits(view).length > 0;

/** The list with the new rule in it: after an "otherwise" rule it would never hold. */
function placed(rules: readonly Rule[], rule: Rule): Rule[] {
  const at = rules.findIndex((r) => r.when.kind === "otherwise");
  return at < 0 ? [...rules, rule] : [...rules.slice(0, at), rule, ...rules.slice(at)];
}

/** `pick` is chosen over what was, if it is offered; where neither is, `otherwise`, which may be nothing. */
interface Field { node: HTMLElement; draw(label: string, choices: readonly Choice[], pick?: string, otherwise?: string): void; value(): string; take(to: string): void }

function field(className: string, changed: (to: string) => void, says?: string): Field {
  const node = el("div", "rule-field");
  let chosen = "";
  const select = picker(className, (to) => { if (to !== NEW) chosen = to; changed(to); }, says ?? "rule-says");
  node.append(select.node);
  return {
    node,
    value: () => chosen,
    take: (to) => { chosen = to; },
    draw: (label, choices, pick, otherwise = choices[0]?.id ?? "") => {
      chosen = pick ?? chosen;
      if (!choices.some((c) => c.id === chosen)) chosen = otherwise;
      select.draw(label, choices, chosen);
    },
  };
}

interface Levels { nodes: HTMLElement[]; draw(over: boolean, cap: Cap, store: string): void; read(): Pair; clear(): void }

/** The two levels, kept in order (withLevel). They start as today's do, on either side, until one is set. */
function levelPair(ctx: ScreenContext, changed: () => void): Levels {
  let over = false;
  let held = firstLevels(over);
  let touched = false;
  const fields = ([["share", "heading/rule_when", "rule-level"], ["until_share", "heading/rule_until", "rule-until"]] as const).map(([which, word, className]) => {
    const node = el("div", "rule-field");
    const says = el("b", which === "share" ? "heard-only" : "");
    const field = levelField(ctx, className, (to) => {
      if (to !== null) { held = withLevel(held, over, which, to); touched = true; }
      changed();
    });
    node.append(says, field.node);
    return { which, word: word as WordId, node, says, field };
  });
  return {
    nodes: fields.map((f) => f.node),
    read: () => held,
    clear: () => { held = firstLevels(over); touched = false; },
    draw: (side, cap, store) => {
      if (over !== side) {
        over = side;
        held = touched ? withLevel(held, over, "share", held.share) : firstLevels(over);
      }
      for (const { which, word, says, field } of fields) {
        setText(says, ctx.word(word));
        field.draw({ share: held[which], cap, label: ctx.word(word), store });
      }
    },
  };
}

export interface NewRule { node: HTMLElement; draw(view: View, day: Wire["Day"]): void; close(): void; focus(): void }

export function newRule(ctx: ScreenContext, send: (rules: Rule[], focus: number) => void, newMix: (owner: string, made: (mix: string) => void) => void): NewRule {
  const node = el("div", "rule-new");
  const button = (className: string): HTMLButtonElement => {
    const b = el("button", className);
    b.type = "button";
    return b;
  };
  const open = button("quiet-button rule-make");
  const full = el("p", "rule-passed");
  const form = el("div", "rule-form");
  const how = el("p", "rule-how");
  const add = button("main-button rule-add");
  const back = button("quiet-button rule-back");
  let now: { view: View; day: Wire["Day"] } | null = null;
  let shown = false;
  const redraw = (): void => { if (now) draw(now.view, now.day); };
  const on = field("rule-store", redraw);
  const side = field("rule-side", redraw, "heard-only");
  const use = field("rule-use", (to) => {
    redraw();
    if (to === NEW && now) newMix(now.day.owner, (mix) => { use.take(`mix ${mix}`); redraw(); });
  });
  const levels = levelPair(ctx, redraw);
  const [level, until] = levels.nodes;
  /** What was waited on at the last draw: a need that is newly picked has its card picked with it. */
  let was = "";
  form.append(how, on.node, side.node, level!, until!, use.node, add, back);
  const close = (): void => { shown = false; was = ""; levels.clear(); redraw(); };
  open.addEventListener("click", () => { tapFeedback(); shown = true; redraw(); });
  back.addEventListener("click", () => { tapFeedback(); close(); });
  add.addEventListener("click", () => {
    if (!now || !use.value()) return;
    const [kind, id] = use.value().split(" ") as ["mix" | "tap", string];
    const waited = on.value();
    const when: Rule["when"] = waited.startsWith(NEED) ? { kind: "need", need: waited.slice(NEED.length), name: null }
      : { kind: "store", store: waited, name: null, over: side.value() === "over", ...marksOf(levels.read()) };
    tapFeedback();
    const rule: Rule = kind === "mix" ? { kind, when, mix: id } : { kind, when, card: id, name: null };
    const next = placed(now.day.rules, rule);
    send(next, next.indexOf(rule));
    close();
  });

  function drawChoices(view: View, day: Wire["Day"]): void {
    on.draw(ctx.word("heading/rule_when"), waits(view));
    const waited = on.value();
    const need = view.rule_needs.find((n) => NEED + n.need === waited);
    for (const part of [side.node, level!, until!]) part.hidden = need !== undefined;
    if (!need) {
      side.draw(ctx.word("heading/rule_when"), [{ id: "under", text: ctx.word("rule_falls") }, { id: "over", text: ctx.word("rule_reaches") }]);
      levels.draw(side.value() === "over", capOf(view, waited), view.stores.find((s) => s.store === waited)?.name ?? "");
    }
    const newly = need !== undefined && waited !== was;
    const met = need?.met_by[0];
    was = waited;
    const choices = uses(ctx, view, day);
    use.draw(ctx.word("heading/rule_run"), choices, newly ? met ? `tap ${met.id}` : "" : undefined, need ? "" : choices.find((c) => c.id !== NEW)?.id ?? "");
    add.disabled = use.value() === "";
  }

  function draw(view: View, day: Wire["Day"]): void {
    now = { view, day };
    const room = day.rules.length < MOST_RULES;
    const part = !room ? full : shown ? form : open;
    if (node.firstChild !== part) node.replaceChildren(part);   // taking it out and back would shut an open picker
    if (!room) { setText(full, ctx.word("rules_full")); return; }
    if (!shown) { setText(open, ctx.word("new_rule")); return; }
    setText(how, ctx.word("rules_how"));
    drawChoices(view, day);
    setText(add, ctx.word("add"));
    setText(back, ctx.word("back"));
  }
  return { node, draw, close, focus: () => { open.focus(); } };
}
