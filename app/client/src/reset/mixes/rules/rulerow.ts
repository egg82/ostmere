// One rule of the list, in its place: at rest a row with nothing to set, and opened, its controls (SC75). The new rule is the same row
// with Add and Back.
import { el } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import type { Chooser } from "./choose";
import { openedRule } from "./opened";
import { restLine } from "./rest";
import type { Hooks, RuleShown } from "./row";
import { onStore, type Draft } from "./ruleset";

export interface RuleRow { node: HTMLElement; when: Chooser; use: Chooser; draw(shown: RuleShown): void; focus(): void; shut(): void }

export function ruleRow(ctx: ScreenContext, hooks: Hooks): RuleRow {
  const node = el("li", "rule-row");
  let now: RuleShown;

  const rest = restLine(hooks, () => now);
  const opened = openedRule(ctx, hooks, (which, to) => {
    const from = now.rule.when;
    if (onStore(from)) hooks.change({ ...now.rule, when: { ...from, [which]: to } } as Draft);
  });
  const { head, body, when, use } = opened;
  node.append(rest.node, head, body);
  node.addEventListener("keydown", (e) => {
    if ((e as KeyboardEvent).key !== "Escape" || !now.open || now.draft || (e.target as HTMLElement).closest("dialog")) return;
    e.preventDefault();
    hooks.toggle(false);
  });

  function draw(shown: RuleShown): void {
    now = shown;
    const on = onStore(shown.rule.when) ? shown.rule.when : null;
    node.classList.toggle("on", shown.on);
    node.classList.toggle("passed", shown.passed);
    node.classList.toggle("open", shown.open);
    rest.node.hidden = shown.open;
    head.hidden = body.hidden = !shown.open;
    if (shown.open) opened.draw(shown, on);
    else rest.draw(shown, on ? shown.marks(on) : "");
  }

  return {
    node,
    when,
    use,
    draw,
    focus: () => { (now.open ? (now.draft ? opened.add : opened.close) : rest.tap).focus(); },
    shut: () => { when.shut(); use.shut(); },
  };
}
