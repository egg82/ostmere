// One rule of the list, one line: what it says, with a store's two levels typed in place and its mix a button that opens it, whether it is the one on, and the buttons that move it and take it out.
import { el, setText, tapFeedback } from "../../../ui/dom";
import { itemsSet } from "../../shell/amounts";
import type { ScreenContext } from "../../shell/screen";
import { leveled, moved, units, type Rule, type StoreRule } from "./ruleset";

export interface RuleShown {
  rules: readonly Rule[];
  at: number;
  /** The sentence. */
  line: string;
  /** The same sentence with a mark where each level and the mix stand. */
  shape: string;
  mix: string;
  /** Why it is passed over, or null. */
  passed: string | null;
  /** It sets what runs now. */
  on: boolean;
}
export interface RuleRow { node: HTMLElement; draw(shown: RuleShown): void }

/** The marks in a shape: the level it starts at, where it lets go, the mix. */
export const SLOTS = { n: "\u0001", m: "\u0002", mix: "\u0003" };

export function ruleRow(ctx: ScreenContext, send: (rules: Rule[], focus?: number) => void, open: ((mix: string) => void) | null): RuleRow {
  const node = el("li", "rule-row");
  const body = el("div", "rule-body");
  const heard = el("span", "heard-only");
  const line = el("span", "rule-line");
  const head = el(open ? "button" : "b", "rule-head");
  const on = el("b", "rule-on");
  const passed = el("span", "rule-passed");
  const tools = el("div", "rule-tools");
  let now: RuleShown = { rules: [], at: 0, line: "", shape: "", mix: "", passed: null, on: false };
  let drawn = "";
  node.tabIndex = -1;
  if (open) {
    (head as HTMLButtonElement).type = "button";
    head.addEventListener("click", () => {
      const rule = now.rules[now.at]!;
      if (rule.kind === "mix") { tapFeedback(); open(rule.mix); }
    });
  }
  const button = (className: string, press: () => Rule[] | null, focus?: () => number): HTMLButtonElement => {
    const b = el("button", `quiet-button ${className}`);
    b.type = "button";
    b.addEventListener("click", () => {
      const next = b.getAttribute("aria-disabled") === "true" ? null : press();
      if (next) { tapFeedback(); send(next, focus?.()); }
    });
    return b;
  };
  const up = button("rule-up", () => moved(now.rules, now.at, -1));
  const down = button("rule-down", () => moved(now.rules, now.at, 1));
  const out = button("rule-out", () => now.rules.filter((_, i) => i !== now.at), () => now.at);
  tools.append(up, down, out);
  const levels = levelFields(ctx, (which, to) => {
    const rule = now.rules[now.at]!;
    if (rule.when.kind === "store") {
      const next = { ...rule, when: leveled(rule.when, which, to) };
      send(now.rules.map((r, i) => (i === now.at ? next : r)));
    }
  });
  body.append(heard, line, tools);
  node.append(body);


  return {
    node,
    draw: (shown) => {
      now = shown;
      const { rules, at } = shown;
      setText(heard, shown.line);
      setText(head, shown.mix);
      if (drawn !== shown.shape) { drawn = shown.shape; line.replaceChildren(...lay(drawn, { [SLOTS.n]: levels.inputs[0]!, [SLOTS.m]: levels.inputs[1]!, [SLOTS.mix]: head })); }
      setText(passed, shown.passed ?? "");
      if (shown.passed === null) passed.remove();
      else body.after(passed);
      node.classList.toggle("on", shown.on);
      setText(on, shown.on ? ctx.word("rule_on") : "");
      if (shown.on) heard.after(on);
      else on.remove();
      const { when } = rules[at]!;
      if (when.kind === "store") levels.draw(when, shown.line);
      setText(out, ctx.word("delete_rule"));
      out.setAttribute("aria-label", `${ctx.word("delete_rule")}: ${shown.line}`);
      for (const [b, word, end] of [[up, "rule_up", at === 0], [down, "rule_down", at === rules.length - 1]] as const) {
        b.setAttribute("aria-label", `${ctx.word(word)}: ${shown.line}`);
        b.setAttribute("aria-disabled", String(end));
        b.hidden = rules.length === 1;
      }
    },
  };
}

type Which = "level_units" | "until_units";

function levelFields(ctx: ScreenContext, set: (which: Which, to: number) => void): { inputs: HTMLInputElement[]; draw(when: StoreRule, line: string): void } {
  let now: StoreRule | null = null;
  const fields = ([["level_units", "rule_when", "rule-level"], ["until_units", "rule_until", "rule-until"]] as const).map(([which, word, className]) => {
    const input = el("input", className);
    input.type = "text";
    input.inputMode = "decimal";
    input.autocomplete = "off";
    input.addEventListener("change", () => {
      const to = units(input.value);
      if (to !== null) set(which, to);
      else if (now) input.value = itemsSet(now[which]);
    });
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") input.blur(); });
    return { which, word, input };
  });
  return {
    inputs: fields.map((f) => f.input),
    draw: (when, line) => {
      now = when;
      for (const { which, word, input } of fields) {
        input.setAttribute("aria-label", `${ctx.word(`heading/${word}`)}: ${line}`);
        if (document.activeElement !== input) input.value = itemsSet(when[which]);
      }
    },
  };
}

/** The words around the levels and the mix. What follows one of them without a space stays on its line. */
function lay(shape: string, slots: Record<string, HTMLElement>): HTMLElement[] {
  const words = (text: string): HTMLElement => {
    const i = el("i", "", text);
    i.setAttribute("aria-hidden", "true");
    return i;
  };
  const parts = shape.split(/([\u0001-\u0003])/);
  const bits: HTMLElement[] = [words(parts[0]!)];
  for (let k = 1; k < parts.length; k += 2) {
    const after = parts[k + 1]!;
    const space = `${after} `.indexOf(" ");
    const bit = el("span", "rule-bit");
    bit.append(slots[parts[k]!]!, words(after.slice(0, space)));
    bits.push(bit, words(after.slice(space)));
  }
  return bits;
}
