// The rule for jobs with one place (SC27, EN44), among the player's rules: at rest a row, and opened, its three parts.
import type { Wire } from "../../../api/reset";
import { el, setText } from "../../../ui/dom";
import type { ScreenContext, View } from "../../shell/screen";
import type { WordId } from "../../shell/words";
import type { List } from "./changes";
import { chooser } from "./choose";
import { arrow, button } from "./row";
import type { Entry, Shown } from "./shown";

export type PartyRule = NonNullable<View["party_order"]>;

/** The id that the row is open by, among the rules' own. */
const ORDER = -2;

const PARTS = [
  { part: "who", word: "order_who", values: ["hand", "rested", "best"] },
  { part: "twice", word: "order_twice", values: ["off", "on"] },
  { part: "me", word: "order_me", values: ["never", "dark", "any"] },
] as const;
type PartId = (typeof PARTS)[number]["part"];

const valueOf = (rule: PartyRule, part: PartId): string => (part === "twice" ? (rule.twice ? "on" : "off") : rule[part]);
const withValue = (rule: PartyRule, part: PartId, value: string): PartyRule =>
  ({ ...rule, [part]: part === "twice" ? value === "on" : value });

interface OrderRow { node: HTMLElement; draw(rule: PartyRule, open: boolean): void; focus(): void; shut(): void }

function row(ctx: ScreenContext, toggle: (on: boolean) => void, pick: (rule: PartyRule) => void): OrderRow {
  const node = el("li", "rule-row rule-order");
  const line = el("div", "rule-line"), tap = button("rule-tap", () => { toggle(true); });
  const waits = el("span", "rule-waits"), run = el("span", "rule-run");
  const head = el("div", "rule-line"), title = el("b", "rule-waits"), close = button("rule-close", () => { toggle(false); });
  const body = el("div", "rule-body");
  let rule: PartyRule, open = false;

  const parts = PARTS.map(({ part, word, values }) => {
    const row = el("div", "rule-second"), label = el("span", "rule-lab");
    const one = chooser(`order-${part}`, (value) => { pick(withValue(rule, part, value)); });
    row.append(label, one.node);
    body.append(row);
    const draw = (): void => {
      const choices = values.map((v) => ({ id: v, text: ctx.word(`${word}=${v}` as WordId) }));
      const value = valueOf(rule, part);
      setText(label, ctx.word(word));
      one.draw({ title: ctx.word(word), close: ctx.word("close"), groups: [{ id: part, title: "", choices }], value, says: choices.find((c) => c.id === value)!.text });
    };
    return { draw, shut: one.shut };
  });
  tap.setAttribute("aria-expanded", "false");
  close.setAttribute("aria-expanded", "true");
  tap.append(waits);
  line.append(el("span", "rule-n"), tap, arrow(), run, el("span", "rule-chev"));
  close.append(el("span", "rule-chev"));
  head.append(el("span", "rule-n"), title, close);
  node.append(el("span", "row-grip"), line, head, body);
  node.addEventListener("keydown", (e) => {
    if ((e as KeyboardEvent).key !== "Escape" || !open || (e.target as HTMLElement).closest("dialog")) return;
    e.preventDefault();
    toggle(false);
  });

  return {
    node,
    draw: (drawn, isOpen) => {
      rule = drawn;
      open = isOpen;
      node.classList.toggle("open", open);
      line.hidden = open;
      head.hidden = body.hidden = !open;
      setText(waits, ctx.word("heading/order_all"));
      setText(title, ctx.word("heading/order_all"));
      setText(run, ctx.word(`order_who=${rule.who}` as WordId));
      close.setAttribute("aria-label", ctx.word("close"));
      for (const p of parts) p.draw();
    },
    focus: () => { (open ? close : tap).focus(); },
    shut: () => { for (const p of parts) p.shut(); },
  };
}

/** The rows' nodes, with this one in the player's own day, before Next and otherwise. */
export function orderRow(ctx: ScreenContext, list: List): (seen: Shown, all: Entry[], rows: HTMLElement[]) => HTMLElement[] {
  const order: OrderRow = row(ctx, (on) => {
    list.draft = null;
    list.open = on ? ORDER : null;
    list.redraw();
    order.focus();
  }, (rule) => { list.ahead.party(rule); });
  return (seen, all, rows) => {
    const rule = seen.day.owner === seen.view.days[0]!.owner ? seen.view.party_order : null;
    if (!rule) {
      order.shut();
      order.node.remove();
      return rows;
    }
    order.draw(rule, list.open === ORDER);
    const other = all.findIndex((e) => e.rule.when?.kind === "otherwise");
    const at = other < 0 ? rows.length : other;
    return [...rows.slice(0, at), order.node, ...rows.slice(at)];
  };
}
