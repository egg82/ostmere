// Who is on a card. On its tile, who else is on a build, or who would go on a job for others: a small face each, three at most and then how many more (SC23), in room that
// is kept with nobody on it, so that nothing moves. On an open card, when it ends and what a full store wastes on it.
import { el, keyed, only, rekey, setText } from "../../ui/dom";
import { face } from "../scene/face";
import { hoursOf, lasting } from "../shell/clock";
import type { ScreenContext, View } from "../shell/screen";
import { keptNow } from "../party/hurt";
import { fill } from "../places/townsrow";
import { reasons } from "../shell/refusal";
import { ledTo, named } from "../talk/leads";
import { barEnds, fullOf, wastedText, whenText, workersOf, type Card } from "./facts";
import type { Part } from "./parts";
import { everyDay } from "./every/day";


/** Those who are to go, in a party that is ordered and waits (1130). Null: none is. */
const ordered = (view: View, card: Card): { id: string; name: string }[] | null =>
  card.job_order === "stands" && card.most > 0 ? view.people.filter((p) => card.usual.includes(p.person)).map((p) => ({ id: p.person, name: p.name })) : null;

export function whoPart(ctx: ScreenContext): Part {
  const node = el("section", "who-when");
  const people = el("ul", "on-it");
  let rows = new Map<string, { node: HTMLElement }>();
  let whens = new Map<string, { node: HTMLElement }>();
  return {
    node,
    draw: ({ card, view, here }) => {
      const on = card.out.length > 0 ? card.out : ordered(view, card) ?? workersOf(view, card.card);
      rows = keyed(people, on, (t) => t.id, rows, () => ({ node: el("li", "one-on-it") }));
      for (const t of on) {
        const drawn = view.people.find((p) => p.person === t.id)?.face ?? null;
        fill(rows.get(t.id)!.node, [t.name, drawn, here, ledTo(view, [{ to: "person", id: t.id, words: t.name }])], () => {
          const name = el("span");
          name.append(named(ctx, view, "person", t.id, t.name, here));
          return [face(ctx.art, t.id, drawn, t.name), name];
        });
      }
      const facts = [...(ordered(view, card) ? reasons(ctx, { blocked: null, cannot_go: keptNow(ctx, view, card) }) : []), restsText(ctx, card), wholeText(ctx, card), ...fullOf(view, card.card).flatMap((f) => [
        ctx.word("store_full", { item: f.name }), wastedText(ctx, f)])].filter((f) => f !== null);
      whens = rekey(facts.map((text, at) => ({ text, at })), (f) => String(f.at), whens, () => ({ node: el("p", "when") }));
      for (const [i, text] of facts.entries()) setText(whens.get(String(i))!.node, text);
      only(node, [...(on.length > 0 ? [people] : []), ...Array.from(whens.values(), (w) => w.node)]);
      node.hidden = node.childElementCount === 0;
    },
  };
}

/** What is left of the whole stage for the player alone, where no time of its end stands and a tap does only part of it (SC23). */
function wholeText(ctx: ScreenContext, card: Card): string | null {
  const rest = card.rest_takes;
  return rest === null || rest === card.tap_takes || card.ready_at !== null || card.back_at !== null ? null : ctx.word("ready_in", { t: lasting(rest) });
}

/** The time left, and beside it how many hours of work a day go into the card, while a mix feeds it (SC24). */
function restsText(ctx: ScreenContext, card: Card): string | null {
  const when = whenText(ctx, card);
  return when !== null && card.work_a_day !== null ? `${when} ${ctx.word("time_rests", { h: hoursOf(card.work_a_day / 3600) })}` : when;
}

export const MOST = 3;

/** Everybody but the player that a tap, a mix or a rule has on it. A mix's people count while its bar goes on. */
function othersOn(view: View, card: Card): View["people"] {
  const me = view.days[0]?.owner;
  const on = new Set([
    ...view.people.filter((p) => p.card === card.card).map((p) => p.person),
    ...view.days.filter((d) => d.job === card.card || d.job_parts.some((j) => j.card === card.card)).map((d) => d.person ?? d.owner),
    ...(barEnds(card) === null ? [] : workersOf(view, card.card).map((t) => t.id)),
    ...card.out.map((t) => t.id),
  ]);
  return view.people.filter((p) => p.person !== me && !p.no_work && on.has(p.person));
}

export function facesOf(ctx: ScreenContext): { node: HTMLElement; draw(card: Card, view: View): void } {
  const node = el("span", "card-who");
  return {
    node,
    draw: (card, view) => {
      // on a job for others that waits: who would go (SC72), and on a party that is ordered
      const would = view.others_jobs.includes(card.card) || ordered(view, card)
        ? (ordered(view, card) ?? card.theirs ?? []).map((t) => ({ person: t.id, name: t.name, face: view.people.find((p) => p.person === t.id)?.face ?? null })) : null;
      node.hidden = would === null && (everyDay(card) || card.stages.length === 0);
      const on: Pick<View["people"][number], "person" | "name" | "face">[] = would ?? (node.hidden ? [] : othersOn(view, card));
      fill(node, on.map((p) => [p.person, p.face, p.name]), () => {
        if (on.length === 0) return [];
        const names = el("span", "heard-only", on.map((p) => p.name).join(", "));
        const more = on.length > MOST ? [el("span", "who-more", `+${on.length - MOST}`)] : [];
        return [...on.slice(0, MOST).map((p) => face(ctx.art, p.person, p.face, p.name)), ...more, names];
      });
    },
  };
}
