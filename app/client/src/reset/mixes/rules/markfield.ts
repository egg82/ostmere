// One mark of an open rule: minus, the number and the percent side by side with a ring on the one the rule keeps, plus.
import { el, setText, tapFeedback } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import { nudge } from "../nudge";
import { fits, markIn, markText, stepped, turned, typedMark, valueOf, type Cap, type Unit, type Which } from "./level";
import type { Mark, StoreRule } from "./ruleset";

export interface MarkShown { when: StoreRule; cap: Cap; store: string }
export interface MarkField { node: HTMLElement; draw(shown: MarkShown): void }

const UNITS: readonly Unit[] = ["units", "share"];

/** One of the two ways a mark is read, with the ring that shows it is the one kept. */
function unitButton(unit: Unit, pressed: () => void): { unit: Unit; b: HTMLButtonElement; says: HTMLElement } {
  const b = el("button", `rule-unit rule-in-${unit}`), ring = el("i", "rule-ring"), says = el("span");
  b.type = "button";
  ring.setAttribute("aria-hidden", "true");
  b.append(ring, says);
  b.addEventListener("click", () => {
    tapFeedback();
    pressed();
  });
  return { unit, b, says };
}

/** `set` is told whether the mark was stepped to: more steps may come. */
export function markField(ctx: ScreenContext, which: Which, set: (to: Mark, going: boolean) => void): MarkField {
  const first = which === "comes_on";
  const node = el("div", `rule-mark rule-mark-${first ? "at" : "until"}`);
  const label = el("span", "rule-lab");
  const two = el("span", "rule-two");
  const input = el("input", "rule-unit rule-type");
  let now: MarkShown;
  let typing = false;
  const step = (way: 1 | -1): boolean => {
    const to = stepped(now.when, which, way, now.cap);
    if (to !== null) set(to, true);
    return stepped(now.when, which, way, now.cap) !== null;
  };
  const less = nudge("\u2212", "level-less", () => step(-1));
  const more = nudge("+", "level-more", () => step(1));
  const pick = (unit: Unit): void => {
    const mark = now.when[which];
    if (mark.kind !== unit) {
      const to = turned(mark, unit, now.cap);
      if (to !== null) set(to, false);
      return;
    }
    typing = true;
    draw();
    input.value = markText(unit, valueOf(mark)).replace(/[%,]/g, "");
    input.focus();
    input.select();
  };
  const units = UNITS.map((unit) => unitButton(unit, () => { pick(unit); }));
  const done = (keep: boolean): void => {
    if (!typing) return;
    typing = false;
    const to = keep ? typedMark(input.value, now.when[which].kind) : null;
    if (to !== null && fits(now.when, which, to, now.cap)) set(to, false);
    draw();
  };
  input.type = "text";
  input.inputMode = "decimal";
  input.autocomplete = "off";
  input.addEventListener("blur", () => { done(true); });
  input.addEventListener("keydown", (e) => {
    const { key } = e as KeyboardEvent;
    if (key !== "Enter" && key !== "Escape") return;
    e.preventDefault();
    e.stopPropagation();
    const kept = units.find((u) => u.unit === now.when[which].kind)!.b;
    done(key === "Enter");
    kept.focus();
  });
  two.append(units[0]!.b, units[1]!.b, input);
  node.append(label, less, two, more);
  node.setAttribute("role", "group");

  function draw(): void {
    const { when, cap, store } = now;
    const word = ctx.word(first ? "heading/rule_when" : "heading/rule_until");
    const mark = when[which];
    setText(label, first ? "" : word);
    node.setAttribute("aria-label", word);
    input.setAttribute("aria-label", word);
    input.hidden = !typing;
    for (const { unit, b, says } of units) {
      const value = markIn(mark, unit, cap);
      const text = value === null ? "" : markText(unit, value);
      setText(says, text);
      b.hidden = value === null || (typing && mark.kind === unit);
      b.setAttribute("aria-pressed", String(mark.kind === unit));
      b.setAttribute("aria-label", `${word}: ${text}`);
    }
    less.setAttribute("aria-label", ctx.word("less_share", { card: store }));
    more.setAttribute("aria-label", ctx.word("more_share", { card: store }));
    less.setAttribute("aria-disabled", String(stepped(when, which, -1, cap) === null));
    more.setAttribute("aria-disabled", String(stepped(when, which, 1, cap) === null));
  }

  return { node, draw: (shown) => { now = shown; draw(); } };
}
