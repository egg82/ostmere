// What stands at the foot of a day, under its rules (SC84): a person's pin, or the tiles of who is on a town mix (SC72).
import { el } from "../../../ui/dom";
import { Places } from "../../places/goes";
import { Pins } from "../../places/pins";
import type { TabContext } from "../../shell/home";
import type { View } from "../../shell/screen";
import { Doing } from "../../work/doing";
import type { Person } from "../../places/idle";
import { townPart } from "../editor/town";

type Day = View["days"][number];

export function dayFoot(ctx: TabContext, redraw: () => void) {
  const node = el("div", "day-foot");
  const person = personFoot(ctx, redraw), town = townFoot(ctx, redraw);
  node.append(person.node, town.node);
  return {
    node,
    draw(view: View, day: Day | undefined, who: Person | undefined): void {
      person.draw(view, who);
      town.draw(view, day?.kind === "town_mix" ? day : null);
    },
    /** The player is on to something else. */
    left(): void { town.left(); },
  };
}

function personFoot(ctx: TabContext, redraw: () => void) {
  const node = el("section", "day-places");
  const pins = new Pins();
  const places = new Places(ctx, (person) => { pins.turn(person); redraw(); });
  node.append(places.stays, places.pin);
  return {
    node,
    draw(view: View, who: Person | undefined): void {
      places.person = who?.person ?? null;
      node.hidden = !who;
      if (who) places.draw(who, view.people.length < 2 ? null : pins.all().has(who.person));
    },
  };
}

/** The town mix page's own tiles, with its Undo. */
function townFoot(ctx: TabContext, redraw: () => void) {
  const node = el("div", "day-town");
  const doing = new Doing(ctx, redraw);
  const who = townPart(ctx, async (move, done) => { if (await doing.ask(move) === "done") done(); redraw(); });
  const undo = el("button", "quiet-button person-undo town-undo", "\u21b6");
  let owner: string | null = null;
  undo.type = "button";
  undo.addEventListener("click", () => { who.takeBack(owner!); });
  node.append(who.node, doing.said, undo);
  function left(): void {
    owner = null;
    who.forget();
    who.arrive();
    doing.forget();
  }
  return {
    node,
    draw(view: View, day: Day | null): void {
      if (owner !== (day?.owner ?? null)) left();
      owner = day?.owner ?? null;
      doing.draw(view);
      node.hidden = !day;
      who.draw(view, day);
      undo.hidden = !day || !who.moved(day.owner);
      undo.setAttribute("aria-label", ctx.word("undo"));
    },
    left,
  };
}
