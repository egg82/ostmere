// A rule's one handle, and the small menu it opens: move up, move down, delete. One is open at a time; Escape, Back, the handle and a tap elsewhere shut it.
import { el, setText, tapFeedback } from "../../../ui/dom";
import { popup } from "../../shell/pick/popup";
import type { ScreenContext } from "../../shell/screen";
import type { RuleShown } from "./rulerow";
import { moved, type Rule } from "./ruleset";

export interface RuleMenu { node: HTMLElement; draw(ctx: ScreenContext): void; shut(): void }

/** Under the handle, or above it where there is no room, and never past an edge of the screen. */
function place(menu: HTMLElement, handle: HTMLElement): void {
  const by = handle.getBoundingClientRect(), { width, height } = menu.getBoundingClientRect();
  const top = by.bottom + height <= window.innerHeight ? by.bottom : by.top - height;
  menu.style.top = `${Math.max(0, Math.min(top, window.innerHeight - height))}px`;
  menu.style.left = `${Math.max(0, by.right - width)}px`;
}

export function ruleMenu(shown: () => RuleShown, send: (rules: Rule[], focus?: number, onHandle?: boolean) => void): RuleMenu {
  const node = el("div", "rule-tools");
  const handle = el("button", "quiet-button rule-handle");
  const menu = el("div", "rule-menu");
  const item = (className: string, press: () => Rule[] | null, focus: () => number, onHandle: boolean): HTMLButtonElement => {
    const b = el("button", `quiet-button ${className}`);
    b.type = "button";
    b.addEventListener("click", () => {
      const next = b.getAttribute("aria-disabled") === "true" ? null : press();
      if (!next) return;
      const to = focus();
      tapFeedback();
      shut();
      handle.focus();
      send(next, to, onHandle);
    });
    return b;
  };
  const up = item("rule-up", () => moved(shown().rules, shown().at, -1), () => shown().at - 1, true);
  const down = item("rule-down", () => moved(shown().rules, shown().at, 1), () => shown().at + 1, true);
  const out = item("rule-out", () => shown().rules.filter((_, i) => i !== shown().at), () => shown().at, false);
  const over = popup(node, handle, menu, () => { place(menu, handle); });
  const { shut } = over;
  handle.type = "button";
  handle.addEventListener("click", () => {
    tapFeedback();
    if (over.open) { shut(); handle.focus(); return; }
    over.show();
    [up, down, out].find((b) => b.getAttribute("aria-disabled") !== "true")!.focus();
  });
  menu.append(up, down, out);
  node.append(handle, menu);

  return {
    node,
    shut,
    draw: (ctx) => {
      const { rules, at, line } = shown();
      handle.setAttribute("aria-label", `${ctx.word("edit")}: ${line}`);
      for (const [b, word, end] of [[up, "rule_up", at === 0], [down, "rule_down", at === rules.length - 1], [out, "delete_rule", false]] as const) {
        setText(b, ctx.word(word));
        b.setAttribute("aria-label", `${ctx.word(word)}: ${line}`);
        b.setAttribute("aria-disabled", String(end));
      }
    },
  };
}
