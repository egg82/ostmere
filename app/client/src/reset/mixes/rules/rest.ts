// A rule's row at rest (SC75): what it waits on and what it runs, with nothing to set.
import { el, setText } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import { arrow, button, type Hooks, type RuleShown, type Thing } from "./row";

/** `head` stands under the line in the place of the mix's name. */
export interface Rest { node: HTMLElement; tap: HTMLButtonElement; draw(shown: RuleShown, head?: HTMLElement): void }

export function restLine(ctx: ScreenContext, hooks: Pick<Hooks, "toggle" | "openMix"> & Partial<Pick<Hooks, "pickUse">>, now: () => RuleShown): Rest {
  const node = el("div", "rule-line");
  const number = el("span", "rule-n"), tap = button("rule-tap", () => { hooks.toggle(true); });
  const waits = el("span", "rule-waits"), small = el("small");
  const also = el("span", "rule-waits rule-also"), alsoMarks = el("small");
  const run = el("span", "rule-run"), mix = button("rule-mix", () => {
    const { rule } = now();
    if (rule.kind === "mix") hooks.openMix(rule.mix);
    else hooks.pickUse?.("new");
  });
  const card = el("span"), why = el("small", "rule-why"), stopped = el("small", "rule-stopped");
  tap.setAttribute("aria-expanded", "false");
  tap.append(waits, small, also, alsoMarks);
  run.append(mix, card, why);
  node.append(number, tap, arrow(), run, el("span", "rule-chev"), stopped);

  const marks = (into: HTMLElement, shown: RuleShown, thing: Thing | null): void => {
    setText(into, thing?.store ? shown.marks(thing.store.on) : "");
    into.hidden = !thing?.store;
  };

  let held: HTMLElement | undefined;
  function draw(shown: RuleShown, head?: HTMLElement): void {
    if (held !== head && held?.parentNode === node) held.remove();
    held = head;
    if (head && head.parentNode !== node) node.append(head);
    setText(number, shown.number);
    setText(waits, shown.thing.name);
    marks(small, shown, shown.thing);
    also.hidden = !shown.also;
    setText(also, shown.also ? `${ctx.word("heading/rule_and").toLowerCase()} ${shown.also.name}` : "");
    marks(alsoMarks, shown, shown.also);
    const none = shown.fixed && shown.rule.kind === null, isMix = none || shown.rule.kind === "mix";
    mix.hidden = !isMix || head !== undefined;
    card.hidden = isMix;
    setText(isMix ? mix : card, none ? ctx.word("new_mix") : shown.runs);
    setText(why, shown.why);
    setText(stopped, shown.stopped);
    stopped.hidden = shown.stopped === "";
  }

  return { node, tap, draw };
}
