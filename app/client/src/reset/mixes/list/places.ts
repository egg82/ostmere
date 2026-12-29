// The town mixes and crews that somebody else can go to, as rows ahead of the mixes in the list on their day (SC72): the one they are
// on is ticked, a press moves them at once, and Edit opens the mix that it runs. Under each, what it does, then what differs for them.
import { el, keyed, setText } from "../../../ui/dom";
import { bentSaid, drawBent } from "../bent";
import { partOpen } from "../../shell/parts";
import { jobsSaid } from "./jobs";
import type { ScreenContext, View } from "../../shell/screen";
import { opens } from "../../sound/press";

type Day = View["days"][number];
type Person = View["people"][number];

/** A town mix or a crew. `mix` is what it runs. `edit` is what Edit opens on its day: "" where a town mix has nothing set yet, and null
 *  where a crew has none to edit. */
export interface Place { id: string; name: string; on: boolean; mix: View["mixes"][number] | undefined; edit: string | null }

/** Whose day it is, where that isn't the player's: a crew of one is its person. */
export const personOf = (view: View, day: Day | undefined): Person | undefined =>
  (day && day !== view.days[0] ? view.people.find((p) => p.person === (day.person ?? day.owner)) : undefined);

/** Where `who` can be moved to from the list on `day`. None for somebody who can't be moved. */
export function placesOf(view: View, who: Person | undefined, day: Day | undefined): Place[] {
  if (!who || who.can_go.length === 0 || !partOpen(view, "mix")) return [];
  const at = (id: string, name: string): Place => {
    const there = view.days.find((d) => d.owner === id), runs = there?.running ?? there?.active;
    const mix = view.mixes.find((m) => m.mix === runs);
    return { id, name, on: who.in_group?.owner === id, mix, edit: mix?.mix ?? (there?.kind === "town_mix" ? "" : null) };
  };
  return [
    ...view.days.filter((d) => d.kind === "town_mix" && who.can_go.includes(d.owner)).map((d) => at(d.owner, d.name)),
    // a crew of one with a mix of their own has it under the crew's id, and no way back to the crew without it
    ...who.crews_to_go.filter((c) => c.id !== day?.owner || (who.in_group?.kind !== "own_mix" && day.own_mix === null)).map((c) => at(c.id, c.name)),
  ];
}

interface PlaceRow { node: HTMLElement; draw(view: View, place: Place, lines: readonly string[]): void }

function placeRow(ctx: ScreenContext, on: { pick(to: string): void; edit(to: string, mix: string): void }): PlaceRow {
  const node = el("li", "tq-row"), pick = el("button", "tq-pick"), side = el("button", "tq-side");
  const tick = el("i"), words = el("span", "tq-words"), name = el("span", "tq-name"), does = jobsSaid(ctx), open = el("small", "tq-jobs"), bent = el("span", "bent");
  let now: Place | null = null;
  pick.type = side.type = "button";
  opens(side);
  tick.setAttribute("aria-hidden", "true");
  words.append(name, " ", does.jobs, open, does.bar, bent);
  pick.append(tick, words);
  node.append(pick, side);
  pick.addEventListener("click", () => { on.pick(now!.id); });
  side.addEventListener("click", () => { on.edit(now!.id, now!.edit!); });
  return {
    node,
    draw: (view, place, lines) => {
      const set = place.mix !== undefined && place.mix.parts.length > 0;
      if (set) does.draw(view, view.days.find((d) => d.owner === place.id), place.mix!);
      does.jobs.hidden = does.bar.hidden = !set;
      open.hidden = set || place.edit === null;
      setText(open, ctx.word("town_open"));
      drawBent(bent, lines);
      now = place;
      node.dataset["place"] = place.id;
      pick.setAttribute("aria-pressed", String(place.on));
      setText(tick, place.on ? "\u2713" : "");
      setText(name, place.name);
      side.hidden = place.edit === null;
      setText(side, ctx.word("edit"));
      side.setAttribute("aria-label", `${ctx.word("edit")}: ${place.name}`);
    },
  };
}

/** Keeps their rows in `list`: put in after the rest, they stand over it. */
export function placeList(ctx: ScreenContext, list: HTMLElement, on: { move(who: string, to: string): void; edit(to: string, mix: string): void }): (view: View, who: Person | undefined, places: Place[]) => void {
  let rows = new Map<string, PlaceRow>(), person = "";
  const hooks = { pick: (to: string): void => { on.move(person, to); }, edit: on.edit };
  return (view, who, places) => {
    person = who?.person ?? "";
    rows = keyed(list, places, (p) => p.id, rows, () => placeRow(ctx, hooks));
    for (const p of places) rows.get(p.id)!.draw(view, p, bentSaid(ctx, view, who!, p.id, p.mix?.parts ?? []));
  };
}
