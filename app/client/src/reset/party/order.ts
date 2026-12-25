// The head of the party board (SC27, EN44): who the rule sends on a job with one place. It is the card's own rule, which one tap makes
// and gives up, or else the rule for every such job, but not while the job waits for the player. What is picked while the last is on its
// way is sent after it. It stays while the job is out.
import type { Wire } from "../../api/reset";
import { el, setText, tapFeedback } from "../../ui/dom";
import { picker } from "../shell/pick/picker";
import type { ScreenContext, View } from "../shell/screen";
import type { WordId } from "../shell/words";
import { Doing } from "../work/doing";
import type { Part } from "../work/parts";

type Pick = Extract<Wire["ActRequest"]["action"], { kind: "set_order" }>["picks"][number];
/** The rows by their card, null for every job's. A row that is null is to go. */
type Rows = ReadonlyMap<string | null, Pick | null>;

const PARTS = [
  { part: "who", word: "order_who", values: ["hand", "rested", "best"] },
  { part: "twice", word: "order_twice", values: ["off", "on"] },
  { part: "me", word: "order_me", values: ["never", "dark", "any"] },
] as const;
type PartId = (typeof PARTS)[number]["part"];

const held = (view: View): Pick[] => view.party_order.map(({ only_card, ...rule }) => ({ ...rule, card: only_card?.id ?? null }));

/** `rows` with what has been picked over them. */
function withPicked(rows: Pick[], picked: Rows): Pick[] {
  const by = new Map<string | null, Pick | null>(rows.map((r) => [r.card, r]));
  for (const [card, row] of picked) by.set(card, row);
  return Array.from(by.values()).filter((r) => r !== null);
}

const valueOf = (rule: Pick, part: PartId): string => (part === "twice" ? (rule.twice ? "on" : "off") : rule[part]);
const withValue = (rule: Pick, part: PartId, value: string): Pick =>
  ({ ...rule, [part]: part === "twice" ? value === "on" : value });

export function orderPart(ctx: ScreenContext): Part {
  const node = el("section", "party-order");
  const title = el("h4", "part-title");
  const own = el("button", "quiet-button order-own");
  const again = el("button", "quiet-button");
  const picked = new Map<string | null, Pick | null>();
  let card: { id: string; one: boolean; every: boolean } | null = null;
  // the last answer's rules, though the page may not have been told it: else what is sent would put back what it changed
  const rows = (): Pick[] => (ctx.actions.view ? withPicked(held(ctx.actions.view), picked) : []);
  const mine = (): Pick | undefined => rows().find((r) => r.card === card?.id);
  const forAll = (): Pick | undefined => rows().find((r) => r.card === null);
  const shown = (): Pick | undefined => mine() ?? (card?.every ? forAll() : undefined);
  const pickers = PARTS.map(({ part, word, values }) => {
    const row = el("div", "order-row");
    const one = picker(`order-pick order-${part}`, (value) => { const rule = shown(); if (rule) wish(rule.card, withValue(rule, part, value)); }, "order-label");
    row.append(one.node);
    const draw = (rule: Pick): void => {
      one.draw(ctx.word(word), values.map((v) => ({ id: v, text: ctx.word(`${word}=${v}` as WordId) })), valueOf(rule, part));
    };
    return { row, draw };
  });
  const show = (): void => {
    const rule = shown();
    node.hidden = !card?.one || !forAll();   // no rows: no rule can be set yet
    again.hidden = !doing.unanswered;
    if (doing.unanswered) setText(again, ctx.word("try_again"));
    if (node.hidden) return;
    title.hidden = rule?.card !== null;
    setText(title, ctx.word("heading/order_all"));
    for (const p of pickers) {
      p.row.hidden = !rule;
      if (rule) p.draw(rule);
    }
    setText(own, ctx.word(!mine() ? "order_own" : card?.every ? "order_none" : "order_none_waits"));
  };
  const doing = new Doing(ctx, show);
  own.type = again.type = "button";
  own.addEventListener("click", () => {
    const all = forAll();
    if (!card || !all) return;
    tapFeedback();
    // Its own starts as what happens to the job now, so the tap alone sends nobody.
    wish(card.id, mine() ? null : { ...all, who: card.every ? all.who : "hand", card: card.id });
  });
  again.addEventListener("click", () => { void send(); });
  node.append(title, ...pickers.map((p) => p.row), own, doing.said, again);

  async function send(): Promise<void> {
    if (doing.busy) return;
    while (picked.size > 0) {
      const sent = new Map(picked);
      const got = await doing.ask({ kind: "set_order", which: "parties", ids: [], picks: rows() }, ctx.actions.untold);
      if (got === null) return;   // no answer: what was picked stands for another try
      if (got !== "done") picked.clear();
      else for (const [key, row] of sent) if (picked.get(key) === row) picked.delete(key);
      show();
    }
  }

  function wish(key: string | null, row: Pick | null): void {
    picked.set(key, row);
    show();
    void send();
  }

  return {
    node,
    said: doing.said,
    draw: (drawn) => {
      card = { id: drawn.card.card, one: drawn.card.one_place, every: drawn.card.every_job };
      doing.draw(drawn.view);
      if (!doing.busy && !doing.unanswered) picked.clear();
      show();
    },
  };
}
