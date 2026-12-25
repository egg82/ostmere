// One rule of the list, in its place: at rest a row with nothing to set, and opened, its controls (SC75). The new rule is the same row
// with Add and Back.
import { el } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import type { Chooser } from "./choose";
import { openedRule } from "./opened";
import { restLine } from "./rest";
import type { Hooks, RuleShown } from "./row";
import { onStore, type StoreRule } from "./ruleset";

export interface RuleRow { node: HTMLElement; when: Chooser; use: Chooser; draw(shown: RuleShown): void; focus(): void; shut(): void }

/** Steps this close together are sent as one change, in milliseconds. */
const SETTLES = 400;

export function ruleRow(ctx: ScreenContext, hooks: Hooks): RuleRow {
  const node = el("li", "rule-row");
  let now: RuleShown;
  /** The marks as stepped or typed, until the list has them. */
  let ahead: StoreRule | null = null;
  let timer = 0;

  const rest = restLine(hooks, () => now);
  const opened = openedRule(ctx, hooks, (which, to, going) => {
    const from = ahead ?? now.rule.when;
    if (!onStore(from)) return;
    ahead = { ...from, [which]: to };
    draw(now);
    window.clearTimeout(timer);
    // the new rule isn't sent, so it has nothing to wait for, and Add may come next
    if (going && !now.draft) timer = window.setTimeout(settle, SETTLES);
    else settle();
  });
  const { head, body, when, use } = opened;
  node.append(rest.node, head, body);
  node.addEventListener("keydown", (e) => {
    if ((e as KeyboardEvent).key !== "Escape" || !now.open || now.draft || (e.target as HTMLElement).closest("dialog")) return;
    e.preventDefault();
    hooks.toggle(false);
  });

  function settle(): void {
    if (hooks.busy()) { timer = window.setTimeout(settle, SETTLES); return; }
    const to = ahead;
    if (!to) return;
    void hooks.change({ ...now.rule, when: to }).then(() => {
      if (ahead === to) { ahead = null; draw(now); }
    });
  }

  function draw(shown: RuleShown): void {
    now = shown;
    const { when: kept } = shown.rule;
    // steps on a store or a side that the rule has left are not the list's to have
    if (ahead && (!onStore(kept) || kept.store !== ahead.store || kept.over !== ahead.over)) ahead = null;
    const from = ahead ?? shown.rule.when;
    const on = onStore(from) ? from : null;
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
    shut: () => { window.clearTimeout(timer); when.shut(); use.shut(); },
  };
}
