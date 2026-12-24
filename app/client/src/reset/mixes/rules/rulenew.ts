// A new rule (SC75): a store, which side of a level, where it lets go, and what it does. It goes in before the first "otherwise" rule.
import type { Wire } from "../../../api/reset";
import { el, keyed, setText, tapFeedback } from "../../../ui/dom";
import { itemsSet } from "../../shell/amounts";
import { realStores } from "../../shell/parts";
import type { ScreenContext, View } from "../../shell/screen";
import type { WordId } from "../../shell/words";
import { leveled, units, type Rule, type StoreRule } from "./ruleset";

/** api/game/requests.py, MOST_ROWS. */
const MOST_RULES = 200;

interface Choice { value: string; text: string }

/** What a rule of this day can do: run a mix, and on the player's own day in the opening, tap a card. */
function uses(view: View, day: Wire["Day"]): Choice[] {
  const taps = day.owner === view.days[0]!.owner ? view.cards.filter((c) => c.queue_as !== null) : [];
  return [...view.mixes.map((m) => ({ value: `mix ${m.mix}`, text: m.name })), ...taps.map((c) => ({ value: `tap ${c.card}`, text: c.name }))];
}

export const canMake = (view: View, day: Wire["Day"]): boolean => realStores(view).length > 0 && uses(view, day).length > 0;

/** The list with the new rule in it: after an "otherwise" rule it would never hold. */
function placed(rules: readonly Rule[], rule: Rule): Rule[] {
  const at = rules.findIndex((r) => r.when.kind === "otherwise");
  return at < 0 ? [...rules, rule] : [...rules.slice(0, at), rule, ...rules.slice(at)];
}

interface Picker { node: HTMLElement; draw(label: string, choices: readonly Choice[]): void; value(): string }

function picker(className: string, changed: () => void, says = el("b")): Picker {
  const node = el("label", "rule-field");
  const select = el("select", className);
  let chosen = "";
  let rows = new Map<string, { node: HTMLOptionElement }>();
  select.addEventListener("change", () => { chosen = select.value; changed(); });
  node.append(says, select);
  return {
    node,
    value: () => chosen,
    draw: (label, choices) => {
      setText(says, label);
      select.setAttribute("aria-label", label);
      rows = keyed(select, [...choices], (c) => c.value, rows, () => ({ node: el("option") }));
      for (const c of choices) {
        const option = rows.get(c.value)!.node;
        option.value = c.value;
        setText(option, c.text);
      }
      if (!choices.some((c) => c.value === chosen)) chosen = choices[0]?.value ?? "";
      select.value = chosen;
    },
  };
}

interface Levels { nodes: HTMLElement[]; draw(ctx: ScreenContext, over: boolean): void; read(): Pair | null; clear(): void }
type Pair = Pick<StoreRule, "level_units" | "until_units">;

/** The two levels as typed, kept in order (leveled): the second starts where the first is. */
function levelPair(changed: () => void): Levels {
  let held: Pair | null = null;
  let over = false;
  const set = (which: keyof Pair, to: number): void => {
    const from: StoreRule = { kind: "store", store: "", name: null, over, ...(held ?? { level_units: to, until_units: to }) };
    const { level_units, until_units } = leveled(from, which, to);
    held = { level_units, until_units };
  };
  const fields = ([["level_units", "heading/rule_when", "rule-level"], ["until_units", "heading/rule_until", "rule-until"]] as const).map(([which, word, className]) => {
    const node = el("label", "rule-field");
    const says = el("b", which === "level_units" ? "heard-only" : "");
    const input = el("input", className);
    input.type = "text";
    input.inputMode = "decimal";
    input.autocomplete = "off";
    input.addEventListener("input", () => { if (units(input.value) === null) input.removeAttribute("aria-invalid"); });
    input.addEventListener("change", () => {
      const to = units(input.value);
      if (to !== null) set(which, to);
      else if (which === "level_units") held = null;
      changed();
    });
    node.append(says, input);
    return { which, word: word as WordId, node, says, input };
  });
  return {
    nodes: fields.map((f) => f.node),
    read: () => held,
    clear: () => { held = null; for (const f of fields) f.input.value = ""; },
    draw: (ctx, side) => {
      if (over !== side) { over = side; if (held) set("level_units", held.level_units); }
      for (const { which, word, says, input } of fields) {
        setText(says, ctx.word(word));
        input.setAttribute("aria-label", ctx.word(word));
        if (document.activeElement !== input) input.value = held ? itemsSet(held[which]) : "";
      }
    },
  };
}

export interface NewRule { node: HTMLElement; draw(view: View, day: Wire["Day"]): void; close(): void; focus(): void }

export function newRule(ctx: ScreenContext, send: (rules: Rule[], focus: number) => void): NewRule {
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
  const store = picker("rule-store", redraw);
  const side = picker("rule-side", redraw, el("b", "heard-only"));
  const use = picker("rule-use", redraw);
  const levels = levelPair(redraw);
  const [level, until] = levels.nodes;
  form.append(how, store.node, side.node, level!, until!, use.node, add, back);
  const close = (): void => { shown = false; levels.clear(); redraw(); };
  open.addEventListener("click", () => { tapFeedback(); shown = true; redraw(); });
  back.addEventListener("click", () => { tapFeedback(); close(); });
  add.addEventListener("click", () => {
    const set = levels.read();
    if (!now || !set) return;
    const [kind, id] = use.value().split(" ") as ["mix" | "tap", string];
    const when: StoreRule = { kind: "store", store: store.value(), name: null, over: side.value() === "over", ...set };
    tapFeedback();
    const rule: Rule = kind === "mix" ? { kind, when, mix: id } : { kind, when, card: id, name: null };
    const next = placed(now.day.rules, rule);
    send(next, next.indexOf(rule));
    close();
  });

  function draw(view: View, day: Wire["Day"]): void {
    now = { view, day };
    const room = day.rules.length < MOST_RULES;
    node.replaceChildren(!room ? full : shown ? form : open);
    if (!room) { setText(full, ctx.word("rules_full")); return; }
    if (!shown) { setText(open, ctx.word("new_rule")); return; }
    setText(how, ctx.word("rules_how"));
    store.draw(ctx.word("heading/rule_when"), realStores(view).map((s) => ({ value: s.store, text: s.name })));
    side.draw(ctx.word("heading/rule_when"), [{ value: "under", text: ctx.word("rule_falls") }, { value: "over", text: ctx.word("rule_reaches") }]);
    levels.draw(ctx, side.value() === "over");
    use.draw(ctx.word("heading/rule_run"), uses(view, day));
    setText(add, ctx.word("add"));
    add.setAttribute("aria-disabled", String(levels.read() === null));
    setText(back, ctx.word("back"));
  }
  return { node, draw, close, focus: () => { open.focus(); } };
}
