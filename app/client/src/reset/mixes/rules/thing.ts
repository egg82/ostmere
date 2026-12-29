// A rule's side and its two marks for one of the things it waits on, where that is a store (SC75).
import { el, setText } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import type { Which } from "./level";
import { markField, type MarkShown } from "./markfield";
import { button, type Thing } from "./row";
import type { Mark, Slot } from "./ruleset";

export interface ThingHooks { side(slot: Slot, over: boolean): void; mark(slot: Slot, which: Which, to: Mark): void }
export interface ThingMarks { nodes: HTMLElement[]; draw(thing: Thing | null, follows: boolean): void }

export function thingMarks(ctx: ScreenContext, hooks: ThingHooks, slot: Slot): ThingMarks {
  const sides = el("div", `rule-bar rule-sides rule-of-${slot}`);
  const under = button("choice rule-under", () => { hooks.side(slot, false); });
  const over = button("choice rule-over", () => { hooks.side(slot, true); });
  const held = el("span", "rule-held");
  sides.append(under, over, held);
  const range = el("div", `rule-range rule-of-${slot}`);
  const fields = (["comes_on", "lets_go"] as const).map((which) => markField(ctx, which, (to) => { hooks.mark(slot, which, to); }));
  range.append(...fields.map((f) => f.node));
  const heading: MarkShown["heading"] = slot === "when" ? "heading/rule_when" : "heading/rule_and";

  function draw(thing: Thing | null, follows: boolean): void {
    const store = thing?.store;
    sides.hidden = range.hidden = !store;
    if (!thing || !store) return;
    setText(under, ctx.word("rule_falls"));
    setText(over, ctx.word("rule_reaches"));
    under.setAttribute("aria-pressed", String(!store.on.over));
    over.setAttribute("aria-pressed", String(store.on.over));
    setText(held, store.held);
    for (const f of fields) f.draw({ when: store.on, cap: store.cap, store: thing.name, heading, follows });
  }

  return { nodes: [sides, range], draw };
}
