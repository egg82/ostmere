// One rule of the list, one line: what it says, with a store's two levels set in place and its mix a button that opens it, whether it is the one on, and the handle that moves it and takes it out.
import { el, setText, tapFeedback } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import { sharesOf, withLevel, type Cap, type Pair } from "./level";
import { levelField } from "./levelfield";
import { ruleMenu } from "./rulemenu";
import { onStore, type Rule, type ShareRule } from "./ruleset";

export interface RuleShown {
  rules: readonly Rule[];
  at: number;
  /** The sentence. */
  line: string;
  /** The same sentence with a mark where each level and the mix stand. */
  shape: string;
  mix: string;
  /** Its store's limit. */
  cap: Cap;
  /** Why it is passed over, or null. */
  passed: string | null;
  /** It sets what runs now. */
  on: boolean;
}
export interface RuleRow { node: HTMLElement; draw(shown: RuleShown): void; shut(): void }

/** The marks in a shape: the level it starts at, where it lets go, the mix. */
export const SLOTS = { n: "\u0001", m: "\u0002", mix: "\u0003" };

/** Steps this close together are sent as one change, in milliseconds. */
const SETTLES = 400;

export interface Sends {
  send(rules: Rule[], focus?: number, onHandle?: boolean): Promise<void>;
  /** One is on its way, and another wouldn't be sent. */
  busy(): boolean;
}

export function ruleRow(ctx: ScreenContext, { send, busy }: Sends, open: ((mix: string) => void) | null): RuleRow {
  const node = el("li", "rule-row");
  const body = el("div", "rule-body");
  const heard = el("span", "heard-only");
  const line = el("span", "rule-line");
  const head = el(open ? "button" : "b", "rule-head");
  const on = el("b", "rule-on");
  const passed = el("span", "rule-passed");
  const text = el("div", "rule-text");
  let now: RuleShown = { rules: [], at: 0, line: "", shape: "", mix: "", cap: null, passed: null, on: false };
  /** The levels as stepped or typed, until the server's list has them. */
  let ahead: ShareRule | null = null;
  let timer = 0;
  const menu = ruleMenu(() => now, (...asked) => { void send(...asked); });
  let drawn = "";
  node.tabIndex = -1;
  if (open) {
    (head as HTMLButtonElement).type = "button";
    head.addEventListener("click", () => {
      const rule = now.rules[now.at]!;
      if (rule.kind === "mix") { tapFeedback(); open(rule.mix); }
    });
  }
  const drawLevels = (): void => {
    const { when } = now.rules[now.at]!;
    const pair = ahead ?? (onStore(when) ? sharesOf(when, now.cap) : null);
    if (onStore(when) && pair) levels.draw({ pair, cap: now.cap, line: now.line, store: when.name ?? "" });
  };
  const settle = (): void => {
    if (busy()) { timer = window.setTimeout(settle, SETTLES); return; }
    const when = ahead;
    if (!when) return;
    void send(now.rules.map((r, i) => (i === now.at ? { ...r, when } : r))).then(() => {
      if (ahead === when) { ahead = null; drawLevels(); }
    });
  };
  const levels = levelFields(ctx, (which, to, stepped) => {
    const { when } = now.rules[now.at]!;
    const pair = ahead ?? (onStore(when) ? sharesOf(when, now.cap) : null);
    if (to === null || !onStore(when) || !pair) return;
    ahead = { kind: "share", store: when.store, over: when.over, name: when.name, ...withLevel(pair, when.over, which, to) };
    drawLevels();
    window.clearTimeout(timer);
    if (stepped) timer = window.setTimeout(settle, SETTLES);
    else settle();
  });
  text.append(heard, line);
  body.append(text, menu.node);
  node.append(body);

  return {
    node,
    shut: () => { window.clearTimeout(timer); menu.shut(); },
    draw: (shown) => {
      now = shown;
      setText(heard, shown.line);
      setText(head, shown.mix);
      if (drawn !== shown.shape) { drawn = shown.shape; line.replaceChildren(...lay(drawn, { [SLOTS.n]: levels.nodes[0]!, [SLOTS.m]: levels.nodes[1]!, [SLOTS.mix]: head })); }
      setText(passed, shown.passed ?? "");
      if (shown.passed === null) passed.remove();
      else body.after(passed);
      node.classList.toggle("on", shown.on);
      setText(on, shown.on ? ctx.word("rule_on") : "");
      if (shown.on) heard.after(on);
      else on.remove();
      drawLevels();
      menu.draw(ctx);
    },
  };
}

interface LevelsShown { pair: Pair; cap: Cap; line: string; store: string }

function levelFields(ctx: ScreenContext, set: (which: keyof Pair, to: number | null, stepped: boolean) => void): { nodes: HTMLElement[]; draw(shown: LevelsShown): void } {
  const fields = ([["share", "rule_when", "rule-level"], ["until_share", "rule_until", "rule-until"]] as const).map(([which, word, className]) =>
    ({ which, word, field: levelField(ctx, className, (to, stepped) => { set(which, to, stepped); }) }));
  return {
    nodes: fields.map((f) => f.field.node),
    draw: ({ pair, cap, line, store }) => {
      for (const { which, word, field } of fields) field.draw({ share: pair[which], cap, label: `${ctx.word(`heading/${word}`)}: ${line}`, store });
    },
  };
}

/** The words around the levels and the mix. What follows one of them without a space stays on its line. */
function lay(shape: string, slots: Record<string, HTMLElement>): HTMLElement[] {
  const words = (text: string): HTMLElement => {
    const i = el("i", "", text);
    i.setAttribute("aria-hidden", "true");
    return i;
  };
  const parts = shape.split(/([\u0001-\u0003])/);
  const bits: HTMLElement[] = [words(parts[0]!)];
  for (let k = 1; k < parts.length; k += 2) {
    const after = parts[k] === SLOTS.mix ? parts[k + 1]! : parts[k + 1]!.replace(/^%/, "");   // a level has its own
    const space = `${after} `.indexOf(" ");
    const bit = el("span", "rule-bit");
    bit.append(slots[parts[k]!]!, words(after.slice(0, space)));
    bits.push(bit, words(after.slice(space)));
  }
  return bits;
}
