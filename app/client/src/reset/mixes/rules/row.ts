// What a rule's row is shown and what it can ask for, and the buttons its parts are made of (SC75).
import { el, tapFeedback } from "../../../ui/dom";
import type { Group } from "./choose";
import type { Cap, Which } from "./level";
import type { Draft, Mark, Slot, StoreRule } from "./ruleset";

/** One thing a rule waits on. */
export interface Thing {
  name: string;
  /** Where it is a store: its two marks, what it can hold, and what it holds against that. */
  store: { on: StoreRule; cap: Cap; held: string } | null;
}

export interface RuleShown {
  rule: Draft;
  /** Its number, or nothing for otherwise. */
  number: string;
  /** What it waits on, or nothing until it is picked, and its second thing, or null for nothing else. */
  thing: Thing;
  also: Thing | null;
  /** Whether each "until" goes along with its start mark. */
  follows: Record<Slot, boolean>;
  /** Its two marks as the row at rest says them, or nothing. */
  marks: (when: StoreRule) => string;
  runs: string;
  why: string;
  /** Why the mix it runs has stopped (SC43), what a town mix with nothing set runs (SC41), or nothing. */
  stopped: string;
  on: boolean;
  passed: boolean;
  open: boolean;
  /** Not in the list yet. */
  draft: boolean;
  /** Where it can't be moved or deleted: the mix for otherwise where no rule says it. */
  fixed: boolean;
  /** The key its row is moved by. Null: it can't be moved. */
  movable: string | null;
  /** What each list has to pick from, and what is picked. */
  when: { groups: Group[]; value: string };
  and: { groups: Group[]; value: string };
  use: { groups: Group[]; value: string };
}

export interface Hooks {
  toggle(open: boolean): void;
  pickWhen(value: string): void;
  pickAnd(value: string): void;
  pickUse(value: string): void;
  side(slot: Slot, over: boolean): void;
  mark(slot: Slot, which: Which, to: Mark): void;
  remove(): void;
  add(): void;
  back(): void;
  openMix(mix: string): void;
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
