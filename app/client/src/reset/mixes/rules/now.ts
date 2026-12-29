// "Now" at the top of anybody's day (SC84): the cards that they are on, as Tasks has them, and words where there is none.
import { el, place, setText } from "../../../ui/dom";
import { hurtNow } from "../../party/hurt";
import { idleSaid, type Person } from "../../places/idle";
import type { ScreenContext, View } from "../../shell/screen";
import { type CardRow, rowsOf } from "../../work/card";
import { counter } from "../../work/count";
import { Looked } from "../../work/looked";
import type { Drafts } from "../drafts";
import { doing } from "../hands";
import { daySays } from "../says";

type Day = View["days"][number];
/** A crew or a town mix shows this many of the cards that its people are on. */
const MOST_CARDS = 3;

/** The words where there is no card, and whether they are the idle ones, which have the dot. */
interface Said { readonly text: string; readonly idle: boolean; readonly hurt?: boolean }

/** The cards that `day` is on, and what to say of it where there is none. */
function onNow(ctx: ScreenContext, drafts: Drafts, view: View, day: Day | undefined, p: Person | undefined): { ids: string[]; said: Said } {
  // a person's words stand under their name (who.ts)
  if (p) return { ids: p.card === null ? [] : [p.card], said: { text: "", idle: false } };
  if (!day) return { ids: [], said: { text: "", idle: false } };
  const idle = (of: Day): Said => ({ text: idleSaid(ctx, view, of), idle: true });
  if (day === view.days[0]) {
    const on = doing(view, ctx.now()), says = daySays(ctx, drafts, view)!;
    const hours = on?.card.card === "" ? on.card.name : "";   // they have no card to show
    const said = day.stands_idle ? idle(day) : { text: hours || says.stopped || says.over || says.idle || ctx.word("your_day"), idle: false };
    const hurt = hurtNow(ctx, view, "player");   // they have no line under a name, so it stands here
    return { ids: on && (hurt === null || view.away_on !== null) ? [on.card.card] : [], said: hurt === null ? said : { text: hurt, idle: false, hurt: true } };
  }
  const count = new Map<string, number>();
  for (const id of day.person_ids) {
    const card = view.people.find((x) => x.person === id)?.card;
    if (card) count.set(card, (count.get(card) ?? 0) + 1);
  }
  const ids = [...count.keys()].sort((a, b) => count.get(b)! - count.get(a)!).slice(0, MOST_CARDS);
  return { ids, said: day.stands_idle ? idle(day) : { text: day.day_off ? ctx.word("off_short") : "", idle: false } };
}

export function nowPart(ctx: ScreenContext, drafts: Drafts): { node: HTMLElement; draw(view: View, day: Day | undefined, person: Person | undefined): void; left(): void } {
  const node = el("section", "day-now"), title = el("h2", "group-title"), list = el("ul", "card-list"), words = el("p");
  const looked = new Looked(ctx);
  let rows = new Map<string, CardRow>(), shown: Parameters<typeof draw> | null = null;
  const count = counter(ctx, () => { if (node.isConnected && shown) draw(...shown); });
  node.append(title, list, words);

  function draw(view: View, day: Day | undefined, person: Person | undefined): void {
    shown = [view, day, person];
    const now = onNow(ctx, drafts, view, day, person);
    const cards = now.ids.flatMap((id) => view.cards.find((c) => c.card === id) ?? []);
    rows = rowsOf(ctx, looked, rows, cards, view.opened !== null);
    place(list, cards.map((c) => rows.get(c.card)!.node));
    for (const c of cards) rows.get(c.card)!.draw(c, view);
    count(view);
    const said = cards.length === 0 || now.said.hurt ? now.said : undefined;
    list.hidden = cards.length === 0;
    words.hidden = !said?.text;
    words.className = said?.hurt ? "hurt-until" : said?.idle ? "idle-said" : "";
    setText(words, said?.text ?? "");
    node.hidden = cards.length === 0 && words.hidden;
    setText(title, ctx.word("heading/day_now"));
  }

  return { node, draw, left: () => { looked.left(); } };
}
