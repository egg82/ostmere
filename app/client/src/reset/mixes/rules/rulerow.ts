// One rule of the list, in its place: at rest a row with nothing to set, and opened, its controls (SC75). The new rule is the same row
// with Add and Back.
import { el } from "../../../ui/dom";
import type { Moves } from "../../../ui/handle/rows";
import type { ScreenContext } from "../../shell/screen";
import type { Chooser } from "./choose";
import { openedRule } from "./opened";
import { restLine } from "./rest";
import type { Hooks, RuleShown } from "./row";

export interface RuleRow { node: HTMLElement; when: Chooser; and: Chooser; use: Chooser; draw(shown: RuleShown, head?: HTMLElement): void; focus(): void; shut(): void }

export function ruleRow(ctx: ScreenContext, hooks: Hooks, moves: Moves): RuleRow {
  const node = el("li", "rule-row"), grip = moves.grip(node);
  let now: RuleShown;

  const rest = restLine(ctx, hooks, () => now);
  const opened = openedRule(ctx, hooks);
  const { head, body, when, and, use } = opened;
  node.append(grip.cell, rest.node, head, body, grip.menu);
  node.addEventListener("keydown", (e) => {
    if ((e as KeyboardEvent).key !== "Escape" || !now.open || now.draft || (e.target as HTMLElement).closest("dialog")) return;
    e.preventDefault();
    hooks.toggle(false);
  });

  function draw(shown: RuleShown, under?: HTMLElement): void {
    now = shown;
    grip.draw(shown.movable);
    node.classList.toggle("on", shown.on);
    node.classList.toggle("passed", shown.passed);
    node.classList.toggle("open", shown.open);
    rest.node.hidden = shown.open;
    head.hidden = body.hidden = !shown.open;
    if (shown.open) opened.draw(shown);
    else rest.draw(shown, under);
  }

  return {
    node,
    when,
    and,
    use,
    draw,
    focus: () => { (now.open ? (now.draft ? opened.add : opened.close) : rest.tap).focus(); },
    shut: () => { when.shut(); and.shut(); use.shut(); },
  };
}
