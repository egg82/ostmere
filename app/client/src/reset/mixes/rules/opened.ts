// An open rule's controls (SC75): its two lists, its two marks, and what moves or removes it. The new rule has Add and Back.
import { el, setText } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import { chooser, type Chooser } from "./choose";
import { arrow, button, type Hooks, type RuleShown } from "./row";
import { thingMarks } from "./thing";

export interface Opened {
  head: HTMLElement;
  body: HTMLElement;
  when: Chooser;
  and: Chooser;
  use: Chooser;
  add: HTMLButtonElement;
  close: HTMLButtonElement;
  draw(shown: RuleShown): void;
}

function footBar(ctx: ScreenContext, hooks: Hooks): { node: HTMLElement; add: HTMLButtonElement; draw(shown: RuleShown): void } {
  const node = el("div", "rule-bar");
  const out = button("quiet-button rule-out", () => { hooks.remove(); });
  const tools = el("span", "queue-tools");
  const up = button("quiet-button queue-up", () => { hooks.move(-1); });
  const down = button("quiet-button queue-down", () => { hooks.move(1); });
  const add = button("main-button rule-add", () => { hooks.add(); });
  const back = button("quiet-button rule-back", () => { hooks.back(); });
  tools.append(up, down);
  node.append(add, back, out, tools);

  function draw(shown: RuleShown): void {
    add.hidden = back.hidden = !shown.draft;
    out.hidden = tools.hidden = shown.draft || shown.fixed;
    if (shown.draft) {
      setText(add, ctx.word("add"));
      setText(back, ctx.word("back"));
      add.setAttribute("aria-disabled", String(shown.when.value === "" || shown.use.value === ""));
    }
    setText(out, ctx.word("delete_rule"));
    up.setAttribute("aria-label", ctx.word("rule_up"));
    down.setAttribute("aria-label", ctx.word("rule_down"));
    up.setAttribute("aria-disabled", String(shown.first));
    down.setAttribute("aria-disabled", String(shown.last));
  }

  return { node, add, draw };
}

export function openedRule(ctx: ScreenContext, hooks: Hooks): Opened {
  const head = el("div", "rule-line");
  const place = el("span", "rule-n"), fixedWaits = el("b", "rule-waits");
  const when = chooser("rule-when", (v) => { hooks.pickWhen(v); });
  const use = chooser("rule-use", (v) => { hooks.pickUse(v); });
  const close = button("rule-close", () => { hooks.toggle(false); });
  close.setAttribute("aria-expanded", "true");
  close.append(el("span", "rule-chev"));
  head.append(place, when.node, fixedWaits, arrow(), use.node, close);

  const body = el("div", "rule-body");
  const second = el("div", "rule-second"), label = el("span", "rule-lab");
  const and = chooser("rule-and", (v) => { hooks.pickAnd(v); });
  second.append(label, and.node);
  const first = thingMarks(ctx, hooks, "when"), also = thingMarks(ctx, hooks, "and_when");
  const foot = footBar(ctx, hooks);
  body.append(...first.nodes, second, ...also.nodes, foot.node);

  function draw(shown: RuleShown): void {
    setText(place, shown.number);
    const plain = shown.rule.when?.kind === "otherwise";
    const waits = shown.thing.name;
    when.node.hidden = plain;
    fixedWaits.hidden = !plain;
    setText(fixedWaits, waits);
    const word = ctx.word("close");
    when.draw({ title: ctx.word("heading/rule_when"), close: word, ...shown.when, says: waits || "\u2014" });
    use.draw({ title: ctx.word("heading/rule_run"), close: word, ...shown.use, says: shown.runs || "\u2014" });
    close.setAttribute("aria-label", word);
    close.hidden = shown.draft;
    second.hidden = plain || shown.when.value === "";
    setText(label, ctx.word("heading/rule_and"));
    and.draw({ title: ctx.word("heading/rule_and"), close: word, ...shown.and, says: shown.also?.name ?? ctx.word("rule_and_none") });
    first.draw(shown.thing, shown.follows.when);
    also.draw(shown.also, shown.follows.and_when);
    foot.draw(shown);
  }

  return { head, body, when, and, use, add: foot.add, close, draw };
}
