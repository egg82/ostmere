// The lines that every place showing a question shares: who asks, since when, what an answer costs and why it can't be picked.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import { face } from "../scene/face";
import { blockedLines } from "../shell/refusal";
import { listed, itemsHeld, itemsNeeded, nameFor } from "../shell/amounts";
import type { ScreenContext, View } from "../shell/screen";
import { linked } from "../talk/leads";

type Answer = Wire["Answer"];
const HOUR = 3600, DAY = 24 * HOUR;
const AGO = new Intl.RelativeTimeFormat("en");

export type Case = "open" | "greyed" | "hidden";

/** An answer that can't be picked says why, or it isn't on screen at all (SC18). */
export function caseOf(a: Answer): Case {
  if (!a.blocked) return "open";
  return a.stands || a.blocked.reason !== null || a.blocked.short.length > 0 ? "greyed" : "hidden";
}

export function since(at: number, now: number): string {
  const s = Math.max(0, now - at);
  if (s >= DAY) return AGO.format(-Math.floor(s / DAY), "day");
  return s >= HOUR ? AGO.format(-Math.floor(s / HOUR), "hour") : AGO.format(-Math.max(1, Math.floor(s / 60)), "minute");
}

/** Everybody who asks, by face and name, and since when. `tapped`: a name leads to where they are. A row that is itself to tap has none.
 * Nobody is named before they are met. On the question's own page their place is kept, since opening it is what meets them. What the
 * player asks alone is asked by nobody. */
export function whoAsks(ctx: ScreenContext, q: Wire["Question"], view: View, tapped = false): HTMLElement {
  const node = el("span", "asks");
  const one = el("span", "asker");
  for (const who of q.asks) one.append(face(ctx.art, who.id, view.people.find((p) => p.person === who.id)?.face ?? null, who.name));
  const names = q.asks.map((who) => who.name), [first] = names, own = q.asks.length === 1 && q.asks[0]!.id === "player";
  if (first !== undefined) {
    const said = el("span");
    const text = names.length > 1 ? ctx.word("asked_by_many", { people: listed(names) }) : ctx.word("asked_by", { person: first });
    said.append(...linked(ctx, view, text, tapped ? q.asks.map((who) => ({ to: "person" as const, id: who.id, words: who.name })) : []));
    one.append(said);
  }
  if (!own && (first !== undefined || tapped)) node.append(one);
  const when = el("span", "since");
  when.append(el("span", "since-when", since(q.asked_at, view.at)));
  if (q.new) when.prepend(el("b", "", ctx.word("new_entry")), " ");
  node.append(when);
  return node;
}

/** What it takes, one entry for each store and one for the work. */
export function takes(a: Answer): string[] {
  const out = a.cost.map((p) => {
    const n = itemsNeeded(p.need_units);
    return `${n} ${nameFor(p, n)}`;
  });
  if (a.work_name !== null) {
    const n = String(Math.ceil((a.cost_work / HOUR) * 10) / 10);
    out.push(`${n} ${nameFor({ name: a.work_name, one: a.work_one }, n)}`);
  }
  return out;
}

/** The cost in one line. Empty: there is none to say. */
export function costLine(ctx: ScreenContext, a: Answer, change: boolean): string {
  const all = takes(a);
  if (all.length === 0) return change ? ctx.word("change_free") : "";
  return change ? ctx.word("change_costs", { cost: listed(all) }) : `${ctx.word("answer_cost")} ${listed(all)}`;
}

/** The cost with what the player has of each thing beside it. */
export function costNode(ctx: ScreenContext, a: Answer): HTMLElement | null {
  const all = takes(a);
  if (all.length === 0) return null;
  const node = el("div", "cost");
  node.append(el("span", "cost-word", ctx.word("answer_cost")));
  all.forEach((text, i) => {
    const row = el("span", "price");
    row.append(el("b", "", text));
    const have = a.cost[i]?.have_units;
    if (typeof have === "number") row.append(" ", el("span", "have", ctx.word("have", { n: itemsHeld(have) })));
    node.append(row);
  });
  return node;
}

/** Why it can't be picked: the written reason, then each thing that is short and by how much. */
export function whyNot(ctx: ScreenContext, a: Answer): HTMLElement[] {
  return a.blocked ? blockedLines(ctx, a.blocked).map((t) => el("p", "why-not", t)) : [];
}
