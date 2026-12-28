// The places somebody can be, moved to at a press (SC72): the town mixes, the crews and a mix of their own, with what takes the last
// move back, why somebody can't be moved, and their pin.
import { el, only, setText } from "../../ui/dom";
import { bentSaid, drawBent, savedParts } from "../mixes/bent";
import { firstTown, newTown } from "../mixes/editor/town";
import type { Action } from "../shell/actions";
import { partOpen } from "../shell/parts";
import { held } from "../shell/focus";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "../work/doing";
import { fill, type Day, type Person } from "./townsrow";

export type ToDay = (owner: string, mix?: string, made?: (mix: string) => void) => void;
/** One of the places they can be. `press` is null where they are. */
interface To { readonly id: string; readonly name: string; readonly press: (() => void) | null }

export class Places {
  /** Whose places these are. */
  person: string | null = null;
  readonly list = el("ul", "person-places");
  readonly stays = el("p", "person-stays");
  readonly undo = el("button", "quiet-button person-undo", "\u21b6");
  readonly pin = el("button", "quiet-button person-pin");
  private readonly doing: Doing;
  private toDay!: ToDay;
  /** The place pressed last, or "undo": the one with the busy mark while a move is on its way. */
  private pressed = "";
  /** What takes the last move back. */
  private back: Action | null = null;

  /** `done` is called once a mix that was made for them in the editor is saved. */
  constructor(private readonly ctx: ScreenContext, private readonly redraw: () => void, turn: (person: string) => void,
    private readonly done: (person: string, back: Action | null) => void) {
    this.doing = new Doing(ctx, redraw);
    this.undo.type = this.pin.type = "button";
    this.undo.addEventListener("click", () => { void this.takeBack(); });
    this.pin.addEventListener("click", () => { turn(this.person!); });
  }

  /** Why the last move wasn't made. */
  get said(): HTMLElement { return this.doing.said; }

  show(person: string, back: Action | null): void {
    this.person = person;
    this.back = back;
  }

  forget(): void {
    this.person = null;
    this.back = null;
    this.doing.forget();
  }

  /** `day`: theirs, where the player can set it. `pinned` is null where a pin is no use. */
  draw(view: View, p: Person, day: Day | undefined, toDay: ToDay, pinned: boolean | null): void {
    const { ctx } = this;
    this.toDay = toDay;
    this.doing.draw(view);
    this.drawPlaces(view, p, day);
    setText(this.stays, p.stays ?? "");
    this.stays.hidden = p.can_go.length > 0 || p.stays === null;
    this.undo.hidden = this.back === null;
    this.undo.setAttribute("aria-label", ctx.word("undo"));
    if (this.doing.busy && this.pressed === "undo") this.undo.setAttribute("aria-busy", "true");
    else this.undo.removeAttribute("aria-busy");
    setText(this.pin, ctx.word(pinned ? "unpin" : "pin"));
    this.pin.hidden = pinned === null;
  }

  /** The town mixes, the crews, and a mix of their own. None for somebody who can't be moved. */
  private drawPlaces(view: View, p: Person, day: Day | undefined): void {
    const movable = p.can_go.length > 0 && partOpen(view, "mix");
    this.list.hidden = !movable;
    if (!movable) { only(this.list, []); return; }
    // somebody who is a crew of one is on their own under the crew's id too
    const own = p.in_group?.kind === "own_mix" || p.in_group?.owner === day?.owner;
    const move = (to: string): Action => ({ kind: "place_people", person_ids: [p.person], goes_to: to });
    const back = own && day ? day.person !== null ? move(day.owner) : { kind: "run_mix" as const, owner: day.owner, mix: day.active } : p.in_group ? move(p.in_group.owner) : null;
    const at = (id: string, name: string): To => ({ id, name, press: p.in_group?.owner === id ? null : () => { void this.send(move(id), back); } });
    const places = [
      ...view.days.filter((d) => d.kind === "town_mix" && p.can_go.includes(d.owner)).map((d) => at(d.owner, d.name)),
      { id: "new_town_mix", name: this.ctx.word("new_town_mix"), press: () => { this.toEditor(newTown(p.person), back); } },
      ...p.crews_to_go.filter((c) => c.id !== day?.owner).map((c) => at(c.id, c.name)),
    ];
    if (day) places.push({ id: "own_mix", name: this.ctx.word("own_mix"), press: own ? null : () => { if (day.person !== null) void this.send(move(day.owner), back); else this.ownMix(day, back); } });
    const now = this.ctx.word("now"), keep = held(this.list);
    const bent = places.map((to) => this.bentAt(view, p, day, own, to.id));
    fill(this.list, [p.person, now, this.doing.busy, places.map((to) => [to.id, to.name, to.press === null]), bent, back], () => places.map((to, i) => {
      const li = el("li"), tile = el(to.press ? "button" : "div", to.press ? "quiet-button person-place" : "person-place theirs", to.name);
      tile.dataset["place"] = to.id;
      if (to.press) {
        tile.setAttribute("type", "button");
        if (this.doing.busy && to.id === this.pressed) tile.setAttribute("aria-busy", "true");
        tile.addEventListener("click", () => {
          if (this.doing.busy) return;
          this.pressed = to.id;
          to.press!();
        });
      } else {
        tile.setAttribute("aria-current", "true");
        tile.append(" ", el("span", "person-now", now));
      }
      if (bent[i]!.length > 0) tile.append(drawBent(el("span", "bent"), bent[i]!));
      li.append(tile);
      return li;
    }));
    keep?.(this.list);
  }

  /** What differs for them of the jobs at the place `to`: a new town mix starts on the open work, as the first one does. */
  private bentAt(view: View, p: Person, day: Day | undefined, own: boolean, to: string): string[] {
    if (to === "new_town_mix") return bentSaid(this.ctx, view, p, firstTown(view)!.owner, []);
    const at = to === "own_mix" ? day! : view.days.find((d) => d.owner === to);
    const mix = to !== "own_mix" || own ? at?.running ?? at?.active : at?.active ?? at?.own_mix;
    return bentSaid(this.ctx, view, p, at?.owner ?? to, savedParts(view, mix));
  }

  /** The mix of theirs, or with none yet the editor on a new one: left without saving, nobody has moved. */
  private ownMix(day: Day, back: Action | null): void {
    const mix = day.active ?? day.own_mix;
    if (mix !== null) { void this.send({ kind: "run_mix", owner: day.owner, mix }, back); return; }
    this.toEditor(day.owner, back);
  }

  /** The editor on a new mix for them, their own or a town mix that isn't made yet: saved, they are up again with what takes them back. */
  private toEditor(owner: string, back: Action | null): void {
    const person = this.person!;
    this.toDay(owner, "", () => {
      this.done(person, back);
      this.undo.focus();
    });
  }

  private async send(action: Action, back: Action | null): Promise<void> {
    const person = this.person;
    if (await this.doing.ask(action) !== "done" || this.person !== person) return;
    this.back = back;
    this.redraw();
    this.undo.focus();
  }

  private async takeBack(): Promise<void> {
    if (this.doing.busy) return;
    const from = this.list.querySelector<HTMLElement>("[aria-current]")?.dataset["place"];
    this.pressed = "undo";
    if (!this.back || await this.doing.ask(this.back) !== "done") return;
    this.back = null;
    this.redraw();
    this.list.querySelector<HTMLElement>(`[data-place="${from}"]`)?.focus();
  }
}
