// One rule of the list: its line, which opens its mix, whether it is the one that is on, the two levels of a store's rule, and the buttons that move it and take it out.
import { el, setText, tapFeedback } from "../../../ui/dom";
import { itemsSet } from "../../shell/amounts";
import type { ScreenContext } from "../../shell/screen";
import { leveled, moved, units, type Rule, type StoreRule } from "./ruleset";

export interface RuleShown {
  rules: readonly Rule[];
  at: number;
  line: string;
  /** Why it is passed over, or null. */
  passed: string | null;
  /** It sets what runs now. */
  on: boolean;
}
export interface RuleRow { node: HTMLElement; draw(shown: RuleShown): void }

export function ruleRow(ctx: ScreenContext, send: (rules: Rule[]) => void, open: ((mix: string) => void) | null): RuleRow {
  const node = el("li", "rule-row");
  const body = el("div", "rule-body");
  const line = el("span", "rule-line");
  const head = el(open ? "button" : "div", "rule-head");
  const on = el("b", "rule-on");
  const passed = el("span", "rule-passed");
  const tools = el("div", "rule-tools");
  let now: RuleShown = { rules: [], at: 0, line: "", passed: null, on: false };
  if (open) {
    (head as HTMLButtonElement).type = "button";
    head.addEventListener("click", () => {
      const rule = now.rules[now.at]!;
      if (rule.kind === "mix") { tapFeedback(); open(rule.mix); }
    });
  }
  const button = (className: string, press: () => Rule[] | null): HTMLButtonElement => {
    const b = el("button", `quiet-button ${className}`);
    b.type = "button";
    b.addEventListener("click", () => {
      const next = b.getAttribute("aria-disabled") === "true" ? null : press();
      if (next) { tapFeedback(); send(next); }
    });
    return b;
  };
  const up = button("rule-up", () => moved(now.rules, now.at, -1));
  const down = button("rule-down", () => moved(now.rules, now.at, 1));
  const out = button("rule-out", () => now.rules.filter((_, i) => i !== now.at));
  tools.append(up, down, out);
  const levels = levelFields(ctx, (which, to) => {
    const rule = now.rules[now.at]!;
    if (rule.when.kind === "store") {
      const next = { ...rule, when: leveled(rule.when, which, to) };
      send(now.rules.map((r, i) => (i === now.at ? next : r)));
    }
  });
  head.append(line);
  body.append(head, tools);
  node.append(body);

  return {
    node,
    draw: (shown) => {
      now = shown;
      const { rules, at } = shown;
      setText(line, shown.line);
      setText(passed, shown.passed ?? "");
      if (shown.passed === null) passed.remove();
      else head.after(passed);
      node.classList.toggle("on", shown.on);
      setText(on, shown.on ? ctx.word("rule_on") : "");
      if (shown.on) head.prepend(on);
      else on.remove();
      const { when } = rules[at]!;
      if (when.kind === "store") { levels.draw(when, shown.line); tools.before(levels.node); }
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

function levelFields(ctx: ScreenContext, set: (which: Which, to: number) => void): { node: HTMLElement; draw(when: StoreRule, line: string): void } {
  const node = el("div", "rule-set");
  let now: StoreRule | null = null;
  const fields = ([["level_units", "rule_when", "rule-level"], ["until_units", "rule_until", "rule-until"]] as const).map(([which, word, className]) => {
    const label = el("label", "rule-field");
    const says = el("b");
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
    label.append(says, input);
    node.append(label);
    return { which, word, says, input };
  });
  return {
    node,
    draw: (when, line) => {
      now = when;
      for (const { which, word, says, input } of fields) {
        setText(says, ctx.word(`heading/${word}`));
        input.setAttribute("aria-label", `${ctx.word(`heading/${word}`)}: ${line}`);
        if (document.activeElement !== input) input.value = itemsSet(when[which]);
      }
    },
  };
}
