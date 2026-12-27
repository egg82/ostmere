// The sheet of somebody on the town's page (SC72): all that their row has, their day, and the places they can be. A press on a
// place moves them at once and the sheet stays, with Undo.
import { el, only, setText } from "../../ui/dom";
import { newTown } from "../mixes/editor/town";
import { dayName } from "../mixes/entry";
import { changeableOn, decidedRows, type Decided } from "../questions/changeable";
import { face } from "../scene/face";
import type { Action } from "../shell/actions";
import { partOpen } from "../shell/parts";
import { held } from "../shell/focus";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "../work/doing";
import { openOver } from "../work/onesheet";
import { atWork, dayButton, factsOf, fill, fillDay, saidOf, type Day, type Person } from "./townsrow";

type ToDay = (owner: string, mix?: string, made?: (mix: string) => void) => void;
/** One of the places they can be. `press` is null where they are. */
interface To { readonly id: string; readonly name: string; readonly press: (() => void) | null }

export class PersonSheet {
  /** Whose sheet is up. */
  person: string | null = null;
  private readonly node = el("dialog", "sheet person-sheet");
  private readonly head = el("div", "person-head");
  private readonly facts = el("div", "person-facts");
  private readonly answers = el("div", "person-answers");
  private readonly day = el("div", "person-day");
  private readonly places = el("ul", "person-places");
  private readonly stays = el("p", "person-stays");
  private readonly undo = el("button", "quiet-button person-undo", "\u21b6");
  private readonly pin = el("button", "quiet-button person-pin");
  private readonly close = el("button", "quiet-button");
  private readonly work: ReturnType<typeof atWork>;
  private readonly doing: Doing;
  private decided = new Map<string, Decided>();
  private dayTap: HTMLButtonElement | null = null;
  private toDay: ToDay | undefined;
  /** What the sheet opened over. */
  private over: HTMLElement | null = null;
  /** The place pressed last, or "undo": the one with the busy mark while a move is on its way. */
  private pressed = "";
  /** What takes the last move back. */
  private back: Action | null = null;

  constructor(private readonly ctx: ScreenContext, turn: (person: string) => void, private readonly redraw: () => void) {
    this.work = atWork(ctx);
    this.doing = new Doing(ctx, redraw);
    this.undo.type = this.pin.type = this.close.type = "button";
    this.undo.addEventListener("click", () => { void this.takeBack(); });
    this.pin.addEventListener("click", () => { turn(this.person!); });
    this.close.addEventListener("click", () => { this.node.close(); });
    const actions = el("div", "sheet-actions");
    actions.append(this.pin, this.close);
    this.node.append(this.head, this.facts, this.answers, this.day, this.places, this.stays, this.doing.said, this.undo, actions);
    this.node.addEventListener("click", (e) => { if (e.target === this.node) this.node.close(); });
    // a name tapped in the sheet leads to a page the sheet would cover
    this.node.addEventListener("click", (e) => { if ((e.target as Element).closest(".way")) this.node.close(); }, true);
    this.node.addEventListener("close", () => { this.person = null; this.back = null; this.doing.forget(); });
  }

  /** `tile` is on the page that it opens over. Drawn before it is up, so that the keyboard finds something in it to stand on. */
  open(person: string, tile: HTMLElement, back: Action | null = null): void {
    this.person = person;
    this.back = back;
    this.over = tile;
    this.redraw();
    openOver(tile, this.node);
  }

  /** `day`: theirs, where the player can set it. `pinned` is null where a pin is no use. */
  draw(view: View, p: Person, says: { doing: string; away: boolean; pinned: boolean | null }, day: Day | undefined, toDay: ToDay | undefined): void {
    const { ctx } = this;
    this.toDay = toDay;
    this.doing.draw(view);
    const facts = factsOf(ctx, view, p, says.away);
    fill(this.head, [p.person, p.face, p.name, p.stands_idle], () => [face(ctx.art, p.person, p.face, p.name, p.stands_idle), el("h3", "sheet-name", p.name)]);
    const doing = !facts.idle && says.doing;
    fill(this.facts, [...facts.shape, doing], () => [saidOf(doing ? el("span", "person-doing", doing) : null, p, facts, this.work.node)]);
    this.work.draw(view, p.card);
    this.decided = decidedRows(ctx, changeableOn(view, { person: p.person }), this.decided);
    only(this.answers, Array.from(this.decided.values(), (r) => r.node));
    this.answers.hidden = this.answers.childElementCount === 0;
    this.day.hidden = !day;
    if (day) this.drawDay(view, day);
    this.drawPlaces(view, p, day);
    setText(this.stays, p.stays ?? "");
    this.stays.hidden = p.can_go.length > 0 || p.stays === null;
    this.undo.hidden = this.back === null;
    this.undo.setAttribute("aria-label", ctx.word("undo"));
    if (this.doing.busy && this.pressed === "undo") this.undo.setAttribute("aria-busy", "true");
    else this.undo.removeAttribute("aria-busy");
    setText(this.pin, ctx.word(says.pinned ? "unpin" : "pin"));
    this.pin.hidden = says.pinned === null;
    setText(this.close, ctx.word("close"));
  }

  private drawDay(view: View, day: Day): void {
    this.dayTap ??= dayButton(day.owner, (owner) => { this.node.close(); this.toDay?.(owner); });
    this.dayTap.dataset["owner"] = day.owner;
    const name = dayName(this.ctx, day);
    fillDay(this.ctx, view, this.dayTap, day, [name], () => {
      const said = el("span", "person-said", name);
      said.setAttribute("aria-hidden", "true");   // the button's own words for who can't see end with it
      return [said];
    });
    if (this.dayTap.parentNode !== this.day) this.day.replaceChildren(this.dayTap);
  }

  /** The town mixes, the crews, and a mix of their own. None for somebody who can't be moved. */
  private drawPlaces(view: View, p: Person, day: Day | undefined): void {
    const movable = p.can_go.length > 0 && partOpen(view, "mix");
    this.places.hidden = !movable;
    if (!movable) { only(this.places, []); return; }
    // somebody who is a crew of one is on their own under the crew's id too
    const own = p.in_group?.kind === "own_mix" || p.in_group?.owner === day?.owner;
    const move = (to: string): Action => ({ kind: "place_people", person_ids: [p.person], goes_to: to });
    const back = own && day ? day.person !== null ? move(day.owner) : { kind: "run_mix" as const, owner: day.owner, mix: day.active } : p.in_group ? move(p.in_group.owner) : null;
    const at = (id: string, name: string): To => ({ id, name, press: p.in_group?.owner === id ? null : () => { void this.send(move(id), back); } });
    const places = [
      ...view.days.filter((d) => d.kind === "town_mix" && p.can_go.includes(d.owner)).map((d) => at(d.owner, d.name)),
      ...this.toDay ? [{ id: "new_town_mix", name: this.ctx.word("new_town_mix"), press: () => { this.newTownMix(p.person, back); } }] : [],
      ...p.crews_to_go.filter((c) => c.id !== day?.owner).map((c) => at(c.id, c.name)),
    ];
    if (day) places.push({ id: "own_mix", name: this.ctx.word("own_mix"), press: own ? null : () => { if (day.person !== null) void this.send(move(day.owner), back); else this.ownMix(day, back); } });
    const now = this.ctx.word("now"), keep = held(this.places);
    fill(this.places, [p.person, now, this.doing.busy, places.map((to) => [to.id, to.name, to.press === null]), back], () => places.map((to) => {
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
      li.append(tile);
      return li;
    }));
    keep?.(this.places);
  }

  /** The mix of theirs, or with none yet the editor on a new one: left without saving, nobody has moved. */
  private ownMix(day: Day, back: Action | null): void {
    const mix = day.active ?? day.own_mix;
    if (mix !== null) { void this.send({ kind: "run_mix", owner: day.owner, mix }, back); return; }
    this.node.close();
    this.toDay?.(day.owner, "");
  }

  /** The editor on a town mix for them that isn't made yet: saved, the sheet is up again with what takes them back. */
  private newTownMix(person: string, back: Action | null): void {
    this.node.close();
    this.toDay?.(newTown(person), "", () => {
      this.open(person, this.over!, back);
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
    const from = this.places.querySelector<HTMLElement>("[aria-current]")?.dataset["place"];
    this.pressed = "undo";
    if (!this.back || await this.doing.ask(this.back) !== "done") return;
    this.back = null;
    this.redraw();
    this.places.querySelector<HTMLElement>(`[data-place="${from}"]`)?.focus();
  }
}
