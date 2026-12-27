// A town mix's own part of the page (SC72): everybody the player can move, as tiles to switch on and off, and the moves to take back.
import { el, keyed, setText } from "../../../ui/dom";
import { face } from "../../scene/face";
import type { Action } from "../../shell/actions";
import type { ScreenContext, View } from "../../shell/screen";

type Day = View["days"][number];
type Move = Extract<Action, { kind: "place_people" }>;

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
    const from = view.people.find((p) => p.person === id)?.in_group?.owner;
    const to = from === day.owner ? firstTown(view)!.owner : day.owner;
    if (to === from) return;   // off the first town mix is nowhere
    send({ kind: "place_people", person_ids: [id], goes_to: to }, () => {
      if (from !== undefined) back.set(day.owner, [...back.get(day.owner) ?? [], { kind: "place_people", person_ids: [id], goes_to: from }]);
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
        t.tap.setAttribute("aria-pressed", String(p.in_group?.owner === day.owner));
      }
    },
    moved: (owner) => (back.get(owner)?.length ?? 0) > 0,
    takeBack: (owner) => {
      const move = back.get(owner)?.at(-1);
      if (move) send(move, () => { back.get(owner)!.pop(); });
    },
  };
}
