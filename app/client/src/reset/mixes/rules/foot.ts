// What stands at the foot of a day, under its rules (SC84): where a person can be (SC72).
import { el } from "../../../ui/dom";
import { Places } from "../../places/goes";
import { Pins } from "../../places/pins";
import type { TabContext } from "../../shell/home";
import { partOpen } from "../../shell/parts";
import type { View } from "../../shell/screen";

type Day = View["days"][number];

export function dayFoot(ctx: TabContext, redraw: () => void) {
  const node = el("section", "day-places");
  const pins = new Pins();
  const places: Places = new Places(ctx, redraw, (person) => { pins.turn(person); redraw(); }, () => {},
    (person, back) => { places.show(person, back); redraw(); });
  node.append(places.list, places.stays, places.said, places.undo, places.pin);
  return {
    node,
    draw(view: View, day: Day | undefined): void {
      const id = day && (day.person ?? (day.kind === "person" ? day.owner : undefined));
      const who = view.people.find((p) => p.person === id);
      if (places.person !== (who?.person ?? null)) {
        places.forget();
        if (who) places.show(who.person, null);
      }
      node.hidden = !who;
      if (!who) return;
      places.draw(view, who, partOpen(view, "mix") && day !== view.days[0] ? day : undefined, ctx.toDay,
        view.people.length < 2 ? null : pins.all().has(who.person));
    },
    /** The player is on to something else. */
    left(): void { places.forget(); },
  };
}
