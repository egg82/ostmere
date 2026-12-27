// Who else is on a build, on its tile: a small face each, three at most and then how many more (SC23). Their room is kept with
// nobody on it, so that nothing moves as one comes or goes.
import { el } from "../../ui/dom";
import { fill } from "../places/townsrow";
import { face } from "../scene/face";
import type { ScreenContext, View } from "../shell/screen";
import { everyDay } from "./every/day";
import { barEnds, type Card, workersOf } from "./facts";

const MOST = 3;

/** Everybody but the player that a tap, a mix or a rule has on it. A mix's people count while its bar goes on. */
function othersOn(view: View, card: Card): View["people"] {
  const me = view.days[0]?.owner;
  const on = new Set([
    ...view.people.filter((p) => p.card === card.card).map((p) => p.person),
    ...view.days.filter((d) => d.job === card.card || d.job_parts.some((j) => j.card === card.card)).map((d) => d.person ?? d.owner),
    ...(barEnds(card) === null ? [] : workersOf(view, card.card).map((t) => t.id)),
    ...card.out.map((t) => t.id),
  ]);
  return view.people.filter((p) => p.person !== me && on.has(p.person));
}

export function facesOf(ctx: ScreenContext): { node: HTMLElement; draw(card: Card, view: View): void } {
  const node = el("span", "card-who");
  return {
    node,
    draw: (card, view) => {
      node.hidden = everyDay(card) || card.stages.length === 0;
      const on = node.hidden ? [] : othersOn(view, card);
      fill(node, on.map((p) => [p.person, p.face, p.name]), () => {
        if (on.length === 0) return [];
        const names = el("span", "heard-only", on.map((p) => p.name).join(", "));
        const more = on.length > MOST ? [el("span", "who-more", `+${on.length - MOST}`)] : [];
        return [...on.slice(0, MOST).map((p) => face(ctx.art, p.person, p.face, p.name)), ...more, names];
      });
    },
  };
}
