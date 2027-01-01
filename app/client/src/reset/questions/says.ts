// The lines that every place showing a question shares: who asks, since when, what an answer costs in one line and why it can't be picked.
import type { Wire } from "../../api/reset";
import { el } from "../../ui/dom";
import { face } from "../scene/face";
import { blockedLines } from "../shell/refusal";
import { inside, listed, itemsNeeded, nameFor } from "../shell/amounts";
import type { ScreenContext, View } from "../shell/screen";
import { linked } from "../talk/leads";

export type Answer = Wire["Answer"];
export type Cost = Pick<Answer, "cost" | "work_name" | "work_one" | "cost_work">;
export const NOTHING: Cost = { cost: [], work_name: null, work_one: null, cost_work: 0 };
const MOST_IN_LINE = 4;
const HOUR = 3600;
const AGO = new Intl.RelativeTimeFormat("en", { numeric: "auto" });

export type Case = "open" | "greyed" | "hidden";

/** An answer that can't be picked says why, or it isn't on screen at all (SC18). */
export function caseOf(a: Answer): Case {
  if (!a.blocked) return "open";
  return a.stands || a.blocked.reason !== null || a.blocked.short.length > 0 ? "greyed" : "hidden";
}

/** "yesterday", then "3 days ago". Nothing on the day itself: only the day is kept, so no hour of it is known (SC16). */
export function since(days: number): string {
  return days > 0 ? AGO.format(-days, "day") : "";
}

/** Everybody who asks, by face and name, and since when. `tapped`: a name leads to where they are. A row that is itself to tap has none.
 * Nobody is named before they are met. On the question's own page their place is kept, since opening it is what meets them. What the
 * player asks alone is asked by nobody. */
export function whoAsks(ctx: ScreenContext, q: Wire["Question"], view: View, tapped = false): HTMLElement {
  const node = el("span", "asks");
  const one = el("span", "asker");
  for (const who of q.asks) one.append(face(ctx.art, who.id, view.people.find((p) => p.person === who.id)?.face ?? null, who.name));
  const names = q.asks.map((who, i) => (i === 0 ? who.name : inside(who))), [first] = names, own = q.asks.length === 1 && q.asks[0]!.id === "player";
  if (first !== undefined) {
    const said = el("span");
    const text = names.length > 1 ? ctx.word("asked_by_many", { people: listed(names) }) : ctx.word("asked_by", { person: first });
    said.append(...linked(ctx, view, text, tapped ? q.asks.map((who, i) => ({ to: "person" as const, id: who.id, words: names[i]! })) : []));
    one.append(said);
  }
  if (!own && (first !== undefined || tapped)) node.append(one);
  const when = el("span", "since");
  when.append(el("span", "since-when", since(q.asked_days)));
  if (q.new) when.prepend(el("b", "", ctx.word("new_entry")), " ");
  node.append(when);
  return node;
}

/** The work it takes, "2 hours of work". */
export function workOf(a: Cost): string | null {
  if (a.work_name === null) return null;
  const n = String(Math.ceil(a.cost_work / HOUR));
  return `${n} ${nameFor({ name: a.work_name, one: a.work_one }, n)}`;
}

/** "0/6" of a job that starts with the answer, as its tile has it. Empty for one stage, and for a job with no last one. */
export function countOf(ctx: ScreenContext, s: NonNullable<Answer["starts"]>): string {
  return s.stage_count !== null && s.stage_count > 1 ? ctx.word("amount", { n: "0", cap: String(s.stage_count) }) : "";
}

/** What it takes, one entry for each store and one for the work. */
export function takes(a: Cost): string[] {
  const work = workOf(a);
  return [...a.cost.map((p) => {
    const n = itemsNeeded(p.need_units);
    return `${n} ${nameFor(p, n)}`;
  }), ...(work === null ? [] : [work])];
}

/** The cost in one line, no more of it than the line has room for. Empty: there is none to say. */
export function costLine(ctx: ScreenContext, a: Answer): string {
  const count = a.starts ? countOf(ctx, a.starts) : "", goods = a.starts ? takes({ ...NOTHING, cost: a.starts.cost }) : [];
  const all = [...takes(a), ...goods.map((g, i) => (i === 0 && count ? `${count.replaceAll(" ", "\u00a0")}, ${g}` : g))];
  return all.length <= MOST_IN_LINE ? listed(all) : `${all.slice(0, MOST_IN_LINE).join(", ")} +${all.length - MOST_IN_LINE}`;
}

/** Why it can't be picked: the written reason, then each thing that is short and by how much. */
export function whyNot(ctx: ScreenContext, a: Answer): HTMLElement[] {
  return a.blocked ? blockedLines(ctx, a.blocked).map((t) => el("p", "why-not", t)) : [];
}
