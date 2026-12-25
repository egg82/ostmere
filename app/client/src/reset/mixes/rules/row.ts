// What a rule's row is shown and what it can ask for, and the buttons its parts are made of (SC75).
import { el, tapFeedback } from "../../../ui/dom";
import type { Group } from "./choose";
import type { Cap } from "./level";
import type { Draft, StoreRule } from "./ruleset";

export interface RuleShown {
  rule: Draft;
  /** Its number, or nothing for otherwise. */
  number: string;
  /** What it waits on. */
  waits: string;
  /** Its two marks as the row at rest says them, or nothing. */
  marks: (when: StoreRule) => string;
  runs: string;
  why: string;
  on: boolean;
  passed: boolean;
  open: boolean;
  /** Not in the list yet. */
  draft: boolean;
  /** Where it can't be moved or deleted: the mix for otherwise where no rule says it. */
  fixed: boolean;
  first: boolean;
  last: boolean;
  /** What each list has to pick from, and what is picked. */
  when: { groups: Group[]; value: string };
  use: { groups: Group[]; value: string };
  cap: Cap;
  /** What its store holds, against its limit. */
  held: string;
}

export interface Hooks {
  toggle(open: boolean): void;
  /** Another rule in this one's place. */
  change(rule: Draft): Promise<void>;
  pickWhen(value: string): void;
  pickUse(value: string): void;
  side(over: boolean): void;
  move(by: -1 | 1): void;
  remove(): void;
  add(): void;
  back(): void;
  openMix(mix: string): void;
  /** One is on its way, and another wouldn't be sent. */
  busy(): boolean;
}

export function button(className: string, pressed: () => void): HTMLButtonElement {
  const b = el("button", className);
  b.type = "button";
  b.addEventListener("click", () => {
    if (b.getAttribute("aria-disabled") === "true") return;
    tapFeedback();
    pressed();
  });
  return b;
}

/** The arrow between what a rule waits on and what it runs: seen, not heard. */
export function arrow(): HTMLElement {
  const to = el("span", "rule-to", "\u2192");
  to.setAttribute("aria-hidden", "true");
  return to;
}
