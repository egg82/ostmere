// One rule of the list, in its place: at rest a row with nothing to set, and opened, its controls (SC75). The new rule is the same row
// with Add and Back.
import { el, setText, tapFeedback } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import { chooser, type Chooser, type Group } from "./choose";
import type { Cap } from "./level";
import { markField } from "./markfield";
import { onStore, type Rule, type StoreRule } from "./ruleset";

export interface RuleShown {
  rule: Rule;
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
  change(rule: Rule): Promise<void>;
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

export interface RuleRow { node: HTMLElement; when: Chooser; use: Chooser; draw(shown: RuleShown): void; focus(): void; shut(): void }

/** Steps this close together are sent as one change, in milliseconds. */
const SETTLES = 400;

function button(className: string, pressed: () => void): HTMLButtonElement {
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
function arrow(): HTMLElement {
  const to = el("span", "rule-to", "\u2192");
  to.setAttribute("aria-hidden", "true");
  return to;
}

export function ruleRow(ctx: ScreenContext, hooks: Hooks): RuleRow {
  const node = el("li", "rule-row");
  let now: RuleShown;
  /** The marks as stepped or typed, until the list has them. */
  let ahead: StoreRule | null = null;
  let timer = 0;

  const rest = el("div", "rule-line");
  const number = el("span", "rule-n"), tap = button("rule-tap", () => { hooks.toggle(true); });
  const waits = el("span", "rule-waits"), small = el("small");
  const run = el("span", "rule-run"), mix = button("rule-mix", () => { if (now.rule.kind === "mix") hooks.openMix(now.rule.mix); });
  const card = el("span"), why = el("small", "rule-why");
  tap.setAttribute("aria-expanded", "false");
  tap.append(waits, small);
  run.append(mix, card, why);
  rest.append(number, tap, arrow(), run, el("span", "rule-chev"));

  const head = el("div", "rule-line");
  const place = el("span", "rule-n"), fixedWaits = el("b", "rule-waits");
  const when = chooser("rule-when", (v) => { hooks.pickWhen(v); });
  const use = chooser("rule-use", (v) => { hooks.pickUse(v); });
  const close = button("rule-close", () => { hooks.toggle(false); });
  close.setAttribute("aria-expanded", "true");
  close.append(el("span", "rule-chev"));
  head.append(place, when.node, fixedWaits, arrow(), use.node, close);

  const body = el("div", "rule-body");
  const sides = el("div", "rule-bar");
  const under = button("choice rule-under", () => { hooks.side(false); });
  const over = button("choice rule-over", () => { hooks.side(true); });
  const held = el("span", "rule-held");
  sides.append(under, over, held);
  const range = el("div", "rule-range");
  const fields = (["at", "until"] as const).map((which) => markField(ctx, which, (to, going) => {
    const from = ahead ?? now.rule.when;
    if (!onStore(from)) return;
    ahead = { ...from, [which]: to };
    draw(now);
    window.clearTimeout(timer);
    // the new rule isn't sent, so it has nothing to wait for, and Add may come next
    if (going && !now.draft) timer = window.setTimeout(settle, SETTLES);
    else settle();
  }));
  range.append(...fields.map((f) => f.node));
  const foot = el("div", "rule-bar");
  const out = button("quiet-button rule-out", () => { hooks.remove(); });
  const tools = el("span", "queue-tools");
  const up = button("quiet-button queue-up", () => { hooks.move(-1); });
  const down = button("quiet-button queue-down", () => { hooks.move(1); });
  const add = button("main-button rule-add", () => { hooks.add(); });
  const back = button("quiet-button rule-back", () => { hooks.back(); });
  tools.append(up, down);
  foot.append(add, back, out, tools);
  body.append(sides, range, foot);
  node.append(rest, head, body);
  node.addEventListener("keydown", (e) => {
    if ((e as KeyboardEvent).key !== "Escape" || !now.open || now.draft) return;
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

  function drawRest(shown: RuleShown, marks: string): void {
    setText(number, shown.number);
    setText(waits, shown.waits);
    setText(small, marks);
    small.hidden = marks === "";
    const isMix = shown.rule.kind === "mix";
    mix.hidden = !isMix;
    card.hidden = isMix;
    setText(isMix ? mix : card, shown.runs);
    setText(why, shown.why);
  }

  function drawOpen(shown: RuleShown, on: StoreRule | null): void {
    setText(place, shown.number);
    const plain = shown.rule.when.kind === "otherwise";
    when.node.hidden = plain;
    fixedWaits.hidden = !plain;
    setText(fixedWaits, shown.waits);
    const word = ctx.word("close");
    when.draw({ title: ctx.word("heading/rule_when"), close: word, ...shown.when, says: shown.waits });
    use.draw({ title: ctx.word("heading/rule_run"), close: word, ...shown.use, says: shown.runs || "\u2014" });
    close.setAttribute("aria-label", word);
    close.hidden = shown.draft;
    sides.hidden = range.hidden = on === null;
    if (on) {
      setText(under, ctx.word("rule_falls"));
      setText(over, ctx.word("rule_reaches"));
      under.setAttribute("aria-pressed", String(!on.over));
      over.setAttribute("aria-pressed", String(on.over));
      setText(held, shown.held);
      for (const f of fields) f.draw({ when: on, cap: shown.cap, store: shown.waits });
    }
    add.hidden = back.hidden = !shown.draft;
    out.hidden = tools.hidden = shown.draft || shown.fixed;
    if (shown.draft) {
      setText(add, ctx.word("add"));
      setText(back, ctx.word("back"));
      add.setAttribute("aria-disabled", String(shown.use.value === ""));
    }
    setText(out, ctx.word("delete_rule"));
    up.setAttribute("aria-label", ctx.word("rule_up"));
    down.setAttribute("aria-label", ctx.word("rule_down"));
    up.setAttribute("aria-disabled", String(shown.first));
    down.setAttribute("aria-disabled", String(shown.last));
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
    rest.hidden = shown.open;
    head.hidden = body.hidden = !shown.open;
    if (shown.open) drawOpen(shown, on);
    else drawRest(shown, on ? shown.marks(on) : "");
  }

  return {
    node,
    when,
    use,
    draw,
    focus: () => { (now.open ? (now.draft ? add : close) : tap).focus(); },
    shut: () => { window.clearTimeout(timer); when.shut(); use.shut(); },
  };
}
