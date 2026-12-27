// A town mix's own part of the page (SC72): everybody the player can move, as tiles to switch on and off, and the moves to take back.
import { el, keyed, setText } from "../../../ui/dom";
import { face } from "../../scene/face";
import type { Action } from "../../shell/actions";
import type { ScreenContext, View } from "../../shell/screen";

type Day = View["days"][number];
type Move = Extract<Action, { kind: "place_people" | "run_mix" }>;

/** What puts them back where they are now. Null: nothing can, as from a crew that they can't be moved to. */
function wayBack(view: View, who: View["people"][number]): Move | null {
  const group = who.in_group;
  if (!group) return null;
  // a person's own mix is no place to be moved to: the mix they had is put on their day again
  if (group.kind === "own_mix") {
    const mix = view.days.find((d) => d.owner === group.owner)?.active;
    return mix ? { kind: "run_mix", owner: group.owner, mix } : null;
  }
  return who.can_go.includes(group.owner) ? { kind: "place_people", person_ids: [who.person], goes_to: group.owner } : null;
}

/** The first town mix, which the others' people go back to. */
export const firstTown = (view: Pick<View, "days">): Day | undefined => view.days.find((d) => d.kind === "town_mix");

export interface TownPart {
  readonly node: HTMLElement;
  /** Null: the day open is no town mix. */
  draw(view: View, day: Day | null): void;
  /** There is a move to take back on this one. */
  moved(owner: string): boolean;
  takeBack(owner: string): void;
}

/** `send` calls `done` once the move is made. */
export function townPart(ctx: ScreenContext, send: (move: Move, done: () => void) => void): TownPart {
  const node = el("section", "mt-who"), title = el("h2", "part-title"), list = el("ul", "could-go-list");
  const back = new Map<string, Move[]>();
  let now: { view: View; day: Day } | null = null;
  let tiles = new Map<string, ReturnType<typeof tile>>();
  node.append(title, list);

  function press(id: string): void {
    const { view, day } = now!;
    const who = view.people.find((p) => p.person === id)!;
    const first = firstTown(view)!.owner, on = who.in_group?.owner === day.owner;
    if (on && day.owner === first) return;   // off the first town mix is nowhere
    const undo = wayBack(view, who);
    send({ kind: "place_people", person_ids: [id], goes_to: on ? first : day.owner }, () => {
      if (undo) back.set(day.owner, [...back.get(day.owner) ?? [], undo]);
    });
  }

  function tile(id: string) {
    const li = el("li", "could-go"), tap = el("button", "candidate"), words = el("span", "person-words"), name = el("span", "person-name");
    tap.type = "button";
    tap.dataset["who"] = id;
    words.append(name);
    tap.addEventListener("click", () => { press(id); });
    li.append(tap);
    return { node: li, tap, words, name };
  }

  return {
    node,
    draw: (view, day) => {
      node.hidden = day === null;
      if (!day) return;
      now = { view, day };
      setText(title, ctx.word("heading/who_is_on"));
      const people = view.people.filter((p) => p.can_go.length > 0);
      tiles = keyed(list, people, (p) => p.person, tiles, (p) => tile(p.person));
      for (const p of people) {
        const t = tiles.get(p.person)!;
        if (!t.tap.firstChild) t.tap.append(el("span", "person-box"), face(ctx.art, p.person, p.face, p.name), t.words);
        setText(t.name, p.name);
        const on = p.in_group?.owner === day.owner;
        t.tap.setAttribute("aria-pressed", String(on));
        t.tap.setAttribute("aria-disabled", String(on && day.owner === firstTown(view)!.owner));
      }
    },
    moved: (owner) => (back.get(owner)?.length ?? 0) > 0,
    takeBack: (owner) => {
      const move = back.get(owner)?.at(-1);
      if (move) send(move, () => { back.get(owner)!.pop(); });
    },
  };
}
