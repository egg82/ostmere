// One level of a rule: minus, the number, plus, and beside a percent the amount it comes to.
import { el, setText } from "../../../ui/dom";
import { itemsSet } from "../../shell/amounts";
import type { ScreenContext } from "../../shell/screen";
import { nudge } from "../nudge";
import { levelStep, levelText, levelTyped, type Cap } from "./level";

export interface LevelShown { /** Null: none is set yet. */ level: number | null; cap: Cap; label: string; store: string }
export interface LevelField { node: HTMLElement; draw(shown: LevelShown): void }

/** `set` is told whether the number was stepped to: more steps may come. Null: what was typed isn't a level. */
export function levelField(ctx: ScreenContext, className: string, set: (to: number | null, stepped: boolean) => void): LevelField {
  const node = el("span", "rule-set");
  const field = el("label", "rule-number");
  const input = el("input", className);
  const sign = el("span", "", "%");
  const amount = el("span", "rule-amount");
  let now: LevelShown = { level: null, cap: null, label: "", store: "" };
  const next = (way: 1 | -1): number | null => levelStep(now.level ?? 0, now.cap, way);
  const step = (way: 1 | -1): boolean => {
    const to = next(way);
    if (to !== null) set(to, true);
    return next(way) !== null;
  };
  const less = nudge("\u2212", "level-less", () => step(-1));
  const more = nudge("+", "level-more", () => step(1));
  const fill = (): void => { input.value = now.level === null ? "" : levelText(now.level, now.cap); };
  node.setAttribute("role", "group");
  input.type = "text";
  input.inputMode = "decimal";
  input.autocomplete = "off";
  input.addEventListener("focus", () => { input.select(); });
  input.addEventListener("change", () => {
    if (now.level !== null && input.value === levelText(now.level, now.cap)) return;
    set(levelTyped(input.value, now.cap), false);
  });
  input.addEventListener("blur", fill);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") input.blur();
    if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
    e.preventDefault();
    step(e.key === "ArrowUp" ? 1 : -1);
    fill();
  });
  field.append(input, sign);
  node.append(less, field, more, amount);
  return {
    node,
    draw: (shown) => {
      now = shown;
      node.setAttribute("aria-label", shown.label);
      input.setAttribute("aria-label", shown.label);
      less.setAttribute("aria-label", ctx.word("less_share", { card: shown.store }));
      more.setAttribute("aria-label", ctx.word("more_share", { card: shown.store }));
      less.setAttribute("aria-disabled", String(next(-1) === null));
      more.setAttribute("aria-disabled", String(next(1) === null));
      sign.hidden = amount.hidden = shown.cap === null;
      setText(amount, shown.cap === null || shown.level === null ? "" : `(${itemsSet(shown.level)})`);
      if (document.activeElement !== input) fill();
    },
  };
}
