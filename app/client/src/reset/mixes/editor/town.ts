// A town mix's own part of the page (SC72): everybody the player can move, as tiles to switch on and off, and the moves to take back.
import { el, keyed, setText } from "../../../ui/dom";
import { bentSaid, drawBent, savedParts } from "../bent";
import type { Part } from "../shares";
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

/** Whose day a town mix is that isn't made yet. No day of the view has such an id. */
export const NEW_TOWN = "new_town_mix:";

/** The view with the town mix that isn't made yet as one more day, where that is what is open: as the first one with nothing set but
 *  `people`, who are switched on for it. */
export function withNew(view: View, owner: string, name: string, people: readonly string[]): View {
  const like = firstTown(view);
  if (owner !== NEW_TOWN || !like) return view;
  const made: Day = { ...like, owner, name, person_ids: [...people], active: null, own_mix: null, running: null, job: null, job_parts: [], line_waits: [], claims: [], idle: null,
    stands_idle: false, day_off: false, crew_has: null, mix_has: null, job_has: null, rules: [], rules_over: [], jobs_over: [], passed: [], rule_on: null, holding: [], background_on: [], and_waits: [], full: [] };
  return { ...view, days: [...view.days.filter((d) => d.owner !== NEW_TOWN), made] };
}

export interface TownPart {
  readonly node: HTMLElement;
  /** `day` is null where the day open is no town mix. `open`: the day in the editor and what its mix has there, saved or not. */
  draw(view: View, day: Day | null, open?: { day: Day; parts: readonly Part[] }): void;
  /** There is a move to take back on this one. */
  moved(owner: string): boolean;
  takeBack(owner: string): void;
  /** Save was pressed with nobody switched on: the tiles come into sight and say so. */
  nobody(): void;
  /** The page is come to anew: who was switched off before is no longer said of them. */
  arrive(): void;
  /** The moves to take back are dropped. */
  forget(): void;
}

function personTile(id: string, press: (id: string) => void) {
  const li = el("li", "could-go"), tap = el("button", "candidate"), words = el("span", "person-words"), name = el("span", "person-name");
  tap.type = "button";
  tap.dataset["who"] = id;
  const bent = el("span", "bent"), went = el("span", "person-does");
  words.append(name, went, bent);
  tap.addEventListener("click", () => { press(id); });
  li.append(tap);
  return { node: li, tap, words, name, bent, went };
}

/** Somebody who isn't moved yet, on the mix that is being made for them: what of its jobs differs (SC41). */
function newcomer(ctx: ScreenContext) {
  const node = el("div", "mt-bent"), name = el("span", "person-name"), bent = el("span", "bent");
  node.append(name, bent);
  /** False: there is nothing to say. */
  function draw(view: View, open: { day: Day; parts: readonly Part[] } | undefined): boolean {
    const who = open && view.people.find((p) => p.person === (open.day.person ?? open.day.owner));
    const moves = who && who.can_go.length > 0 && open.day.kind !== "town_mix" && who.in_group?.kind !== "own_mix";
    const lines = moves ? bentSaid(ctx, view, who, open.day.owner, open.parts) : [];
    if (moves) setText(name, who.name);
    drawBent(bent, lines);
    node.hidden = lines.length === 0;
    return !node.hidden;
  }
  return { node, draw };
}

/** One person's tile: whether they are on it, what of its jobs differs for them, and where somebody switched off went. */
function drawTile(ctx: ScreenContext, t: ReturnType<typeof personTile>, p: View["people"][number], view: View, day: Day, parts: readonly Part[], off: ReadonlySet<string>): void {
  if (!t.tap.firstChild) t.tap.append(el("span", "person-box"), face(ctx.art, p.person, p.face, p.name), t.words);
  setText(t.name, p.name);
  const made = day.owner === NEW_TOWN, first = firstTown(view)!.owner;
  drawBent(t.bent, bentSaid(ctx, view, p, made ? first : day.owner, parts));
  const on = made ? day.person_ids.includes(p.person) : p.in_group?.owner === day.owner;
  t.tap.setAttribute("aria-pressed", String(on));
  t.tap.setAttribute("aria-disabled", String(on && day.owner === first));
  setText(t.went, !on && off.has(`${day.owner} ${p.person}`) ? view.days.find((d) => d.owner === p.in_group?.owner)?.name ?? p.in_group?.name ?? "" : "");
}

/** `send` calls `done` once the move is made, and ends when nothing more will come of it. `pick`: who is switched on for a town mix
 *  that isn't made yet, where a press moves nobody. */
export function townPart(ctx: ScreenContext, send: (move: Move, done: () => void) => Promise<void>, pick?: (people: string[]) => void): TownPart {
  const node = el("section", "mt-who"), title = el("h2", "part-title"), list = el("ul", "could-go-list");
  const none = el("p", "refused");
  none.setAttribute("role", "status");
  const back = new Map<string, Move[]>(), off = new Set<string>();
  let now: { view: View; day: Day } | null = null;
  let tiles = new Map<string, ReturnType<typeof personTile>>();
  const one = newcomer(ctx);
  node.append(title, none, list, one.node);

  const waiting: { id: string; owner: string }[] = [];

  /** A tile has the busy mark from its press until its move is in. */
  function busy(): void {
    for (const [id, t] of tiles) {
      if (waiting.some((w) => w.id === id && w.owner === now!.day.owner)) t.tap.setAttribute("aria-busy", "true");
      else t.tap.removeAttribute("aria-busy");
    }
  }

  /** A press made while another is on its way waits its turn: so many are moved as fast as they are pressed (SC72). */
  async function press(id: string): Promise<void> {
    const { owner, person_ids: on } = now!.day;
    if (owner === NEW_TOWN) { pick!(on.includes(id) ? on.filter((p) => p !== id) : [...on, id]); return; }
    const first = waiting.push({ id, owner: now!.day.owner }) === 1;
    busy();
    if (!first) return;
    while (waiting.length > 0) {
      // one that wasn't taken: the page says why, and what was pressed after it was pressed against what isn't so
      if (await move(waiting[0]!)) waiting.shift();
      else waiting.length = 0;
      busy();
    }
  }

  async function move({ id, owner }: { id: string; owner: string }): Promise<boolean> {
    const { view } = now!;
    const who = view.people.find((p) => p.person === id);
    const first = firstTown(view)!.owner, on = who?.in_group?.owner === owner;
    if (!who || on && owner === first) return true;   // off the first town mix is nowhere
    const undo = wayBack(view, who);
    let done = false;
    await send({ kind: "place_people", person_ids: [id], goes_to: on ? first : owner }, () => {
      done = true;
      if (on) off.add(`${owner} ${id}`);
      if (undo) back.set(owner, [...back.get(owner) ?? [], undo]);
    });
    return done;
  }

  return {
    node,
    draw: (view, day, open) => {
      const alone = one.draw(view, day ? undefined : open);
      node.hidden = day === null && !alone;
      title.hidden = list.hidden = day === null;
      if (day?.owner !== NEW_TOWN || day.person_ids.length > 0 || !open?.parts.length) setText(none, "");
      if (!day) return;
      const parts = open?.parts ?? savedParts(view, day.running ?? day.active);
      now = { view, day };
      setText(title, ctx.word("heading/who_is_on"));
      const people = view.people.filter((p) => p.can_go.length > 0);
      tiles = keyed(list, people, (p) => p.person, tiles, (p) => personTile(p.person, (id) => { void press(id); }));
      for (const p of people) drawTile(ctx, tiles.get(p.person)!, p, view, day, parts, off);
      busy();
    },
    moved: (owner) => (back.get(owner)?.length ?? 0) > 0,
    takeBack: (owner) => {
      const move = back.get(owner)?.at(-1);
      if (move) void send(move, () => { back.get(owner)!.pop(); });
    },
    nobody: () => {
      setText(none, ctx.word("town_nobody"));
      node.scrollIntoView({ block: "start" });
    },
    arrive: () => { off.clear(); },
    forget: () => { back.clear(); },
  };
}
